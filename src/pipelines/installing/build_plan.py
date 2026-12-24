"""Works out every file to write or remove. Hooks and settings of others are kept as they are."""
import json

HOOKS = (("PostToolUse", "Edit|Write|NotebookEdit", "hook"), ("Stop", None, "hook"), ("PreToolUse", "Bash", "gate"))


def is_ours(hook: dict) -> bool:
    return hook.get("command", "").split(" ")[0].endswith("/patternlint")


def new_hooks(hooks: dict, link: str, removing: bool) -> dict:
    kept = {}
    for event, groups in hooks.items():
        left = [group | {"hooks": rest} for group in groups if (rest := [h for h in group.get("hooks", []) if not is_ours(h)])]
        kept |= {event: left} if left else {}
    for event, matcher, command in () if removing else HOOKS:
        ours = {"hooks": [{"type": "command", "command": f"{link} {command}", "timeout": 30}]}
        kept[event] = [*kept.get(event, []), ({"matcher": matcher} if matcher else {}) | ours]
    return kept


def build_plan(now: dict, problems: list[str], removing: bool) -> dict:
    if problems:
        return {}
    settings = json.loads(now["settings"])
    hooks = new_hooks(settings.get("hooks") or {}, now["link"], removing)
    settings = {k: v for k, v in settings.items() if k != "hooks"} | ({"hooks": hooks} if hooks else {})
    path, skill = f"{now['claude']}/settings.json", f"{now['claude']}/skills/patternlint/SKILL.md"
    write = {path: json.dumps(settings, indent=2, ensure_ascii=False) + "\n"}
    if removing:
        ours = not settings and not now["has_backup"]           # there was no settings.json before us
        return {"write": {} if ours else write, "backup": [], "link": {}, "empty": [skill.rsplit("/", 1)[0], skill.rsplit("/", 2)[0]],
                "remove": [skill, *([] if now["link_taken"] else [now["link"]]), *([path] if ours else [])]}
    return {"write": write | {skill: now["skill"]}, "backup": [path], "remove": [], "empty": [],
            "link": {now["link"]: f"{now['package']}/bin/patternlint"}}
