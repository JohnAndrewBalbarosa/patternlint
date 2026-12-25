"""Builds the text for each command."""
import json
from collections import Counter
from dataclasses import asdict

from shared.nodes.draw_flow import draw_flow

THREAD_TITLES = {"threaded": "THREADED      starts threads itself", "async": "ASYNC         waits on many things in one thread",
                 "can-thread": "CAN THREAD    nothing found that stops it", "one-at-a-time": "ONE AT A TIME would clash, or acts on the outside"}


def build_answer(result, filtered) -> str:
    if result.error:
        return f"patternlint: {result.error}"
    if result.answer:
        return result.answer
    if result.command == "rules":
        return "\n".join(f"{name:32} {rule['severity']:8} {rule['title']}" for name, rule in result.rules.items())
    if result.command == "explain":
        return explain(result)
    if result.command == "threads":
        return thread_table(result)
    if result.command == "flow":
        return draw_flow(result.units, result.config, as_json=result.options["json"])
    return check_text(result, filtered)


def explain(result) -> str:
    rule = result.rules.get(result.options["rule"])
    if not rule:
        near = [name for name in result.rules if result.options["rule"].split("/")[-1] in name]
        return f"No such rule: {result.options['rule']}." + (f" Did you mean {', '.join(near)}?" if near else "")
    return f"{result.options['rule']} ({rule['severity']})\n{rule['title']}.\n\nWhy: {rule['why']}\nFix: {rule['fix']}"


def thread_table(result) -> str:
    if result.options["json"]:
        return json.dumps([asdict(status) for status in result.threads], indent=1)
    text = []
    for status, title in THREAD_TITLES.items():
        rows = [row for row in result.threads if row.status == status]
        if rows:
            text += [f"\n{title}  ({len(rows)})", *(f"  {row.path}:{row.line or 1}  {row.why}" for row in rows)]
    return "\n".join(text).strip()


def check_text(result, filtered) -> str:
    hints = [f for f in filtered.shown if f.severity == "hint"]
    shown = [f for f in filtered.shown if f.severity != "hint" or result.options.get("hints")]
    count = Counter(f.severity for f in filtered.shown)
    if result.options.get("json"):
        return json.dumps({"pattern": result.config.get("pattern"), "files": len(result.units), "counts": count,
                           "accepted": filtered.accepted, "findings": [asdict(f) for f in shown]}, indent=1)
    if result.command in ("hook", "gate") and not count["error"]:
        return ""
    text = [f"{f.path}:{f.line}: {f.severity} {f.rule}: {f.message}\n    fix: {result.rules[f.rule]['fix']}" for f in shown]
    if result.command == "gate":
        return "\n".join(text)
    what = f"{sum(not path.endswith('.svg') for path in result.plans)} UML files" if result.command == "uml" else f"{len(result.units)} files, pattern {result.config.get('pattern')}"
    total = f"{what}: {count['error']} errors, {count['warning']} warnings"
    extra = [f"{len(hints)} hints (--hints)" if hints and not result.options.get("hints") else "",
             f"{filtered.redrawn}, drawn again now" if filtered.redrawn else "",
             f"{filtered.accepted} accepted in the baseline" if filtered.accepted else "",
             f"{filtered.allowed} allowed in the code" if filtered.allowed else ""]
    return "\n".join([*text, ", ".join(filter(None, [total, *extra]))])
