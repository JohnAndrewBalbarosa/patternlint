"""Sets each severity, then takes out rules that are off, allowed lines and accepted problems."""
import re
from collections import Counter
from dataclasses import dataclass, replace

from machine.job import Finding

ALLOW = re.compile(r"patternlint:\s*allow\s+([\w/-]+)[\s:,-]+\w")       # a reason after the rule is required
ORDER = {"error": 0, "warning": 1, "hint": 2}


@dataclass(frozen=True)
class Filtered:
    shown: tuple[Finding, ...]
    everywhere: tuple[Finding, ...]     # shown, also outside the file that was just edited: for the picture
    accepted: int
    allowed: int
    redrawn: str                # what was wrong with the pictures, when this run repairs it
    keys: tuple[str, ...]       # everything a baseline would accept


def key(finding: Finding) -> str:
    return f"{finding.rule} | {finding.path} | {finding.message}"


def near(text: list[str], line: int) -> list[str]:
    """The line itself, and the one above it when that is only a comment."""
    above = text[line - 2: line - 1] if line > 1 else []
    return [*text[line - 1: line], *(a for a in above if a.lstrip().startswith(("#", "//", "/*", "*")))]


def is_edited(path: str, config: dict) -> bool:
    """Is this finding about the file Claude just edited? The code may start at the project, at its root or at src/."""
    project, root = config["project"], config["root"]
    return config["edited"] in {f"{project}/{folder}{path}" for folder in ([f"{root.strip('/')}/"] if root else ["", "src/"])} | {f"{project}/{path}"}


def filter_findings(result, accepted: tuple[str, ...]) -> Filtered:
    lines = {unit.path: unit.text.split("\n") for unit in result.units}
    left, shown, keys, allowed, known = Counter(accepted), [], [], 0, 0
    redrawn = ""
    repairs = result.command in ("check", "hook", "graph") and result.config.get("follows") and not result.options.get("no_draw")
    for finding in dict.fromkeys(result.findings):
        if finding.rule.startswith("common/visuals-") and repairs:
            redrawn = "pictures were " + ("missing" if finding.rule.endswith("missing") else finding.message)
            continue
        severity = result.config["severity"].get(finding.rule, result.rules[finding.rule]["severity"])
        if severity == "off":
            continue
        text = lines.get(finding.path, [])
        if any(m[1] == finding.rule for line in near(text, finding.line) for m in ALLOW.finditer(line)):
            allowed += 1
            continue
        if severity != "hint":
            keys.append(key(finding))
        if left[key(finding)] > 0:
            left[key(finding)] -= 1
            known += 1
            continue
        shown.append(replace(finding, severity=severity))
    shown.sort(key=lambda f: (ORDER[f.severity], f.path, f.line, f.rule, f.message))
    here = [f for f in shown if is_edited(f.path, result.config)] if result.config.get("edited") else shown
    return Filtered(tuple(here), tuple(shown), known, allowed, redrawn, tuple(keys))
