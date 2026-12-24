"""Checks the folder structure before anything is written, so a half install cannot happen."""
import json

NEEDED = ("bin/patternlint", "src/main.py", "src/config/defaults.toml", "claude/SKILL.md")


def has_shape(settings) -> bool:
    """{"hooks": {event: [{"hooks": [{...}]}]}}, as Claude Code writes it."""
    hooks = settings.get("hooks", {}) if isinstance(settings, dict) else None
    return isinstance(hooks, dict) and all(
        isinstance(groups, list) and all(isinstance(g, dict) and isinstance(g.get("hooks", []), list)
                                         and all(isinstance(h, dict) for h in g.get("hooks", [])) for g in groups)
        for groups in hooks.values())


def check_package(now: dict, removing: bool) -> list[str]:
    problems = [f"the package has no {name}" for name in NEEDED if name not in now["files"]]
    if not now["claude_exists"]:
        problems.append(f"no Claude folder at {now['claude']} (from {now['source']}); set CLAUDE_CONFIG_DIR in .env")
    try:
        settings = json.loads(now["settings"])
        if not has_shape(settings):
            problems.append("settings.json does not have the expected shape")
    except ValueError as error:
        problems.append(f"settings.json is not valid JSON: {error}")
    if now["link_taken"] and not removing:
        problems.append(f"{now['link']} is another program, not a link of ours")
    return problems
