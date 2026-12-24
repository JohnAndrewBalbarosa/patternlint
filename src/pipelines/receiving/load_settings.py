"""Loads the rule catalogue and the project settings."""
from ports.read import ReadPort

MERGED = ("severity", "visuals", "dfa-dag", "controller-gateway")
LEVELS = ("error", "warning", "hint", "off")
KINDS = {dict: "table", list: "list", int: "number"}


def check_types(own: dict, tool: dict, place: str = "") -> None:
    """Stops on a setting of the wrong kind, before it can break a check half way."""
    for name, value in own.items():
        if name in tool and not isinstance(value, (int, float) if isinstance(tool[name], int) else type(tool[name])):
            raise ValueError(f"patternlint.toml: {place}{name} must be a {KINDS.get(type(tool[name]), 'text')}")
        if name in MERGED and name != "severity":
            check_types(value, tool.get(name, {}), f"{name}.")
    wrong = [f"{rule} = {value!r}" for rule, value in own.get("severity", {}).items() if value not in LEVELS]
    if wrong:
        raise ValueError(f"patternlint.toml: a severity is one of {', '.join(LEVELS)}, not {', '.join(wrong)}")


def load_settings(command: dict, read: ReadPort) -> dict:
    tool = read.tool_config()
    rules = tool.pop("rules")
    if command["command"] in ("rules", "explain", "gate", "install", "uninstall"):
        return {"rules": rules, "config": tool}
    try:
        hook = read.hook_input() if command["command"] == "hook" else {}
        edited = (hook.get("tool_input") or {}).get("file_path") or hook.get("cwd") or ""
        if command["command"] == "hook" and not edited:
            return {"rules": rules, "config": tool, "skip": True}
        project, own = read.project_config(edited or command["path"], command.get("config"))
        if edited and not own:
            return {"rules": rules, "config": tool, "skip": True}
        check_types(own, tool)
        unknown = [name for name in own.get("severity", {}) if name not in rules]
        if unknown:
            raise ValueError(f"patternlint.toml: no such rule: {', '.join(unknown)}")
        if not command.get("save_baseline") and not command.get("no_baseline"):
            read.baseline(project)              # a broken one must stop here, not half way
    except (OSError, ValueError) as error:
        return {"rules": rules, "config": tool, "error": str(error)}
    config = tool | {k: v for k, v in own.items() if k not in MERGED} | {k: tool.get(k, {}) | own.get(k, {}) for k in MERGED}
    config["exclude"] = [*tool["exclude"], *own.get("exclude", [])]
    return {"rules": rules, "config": config | {"project": project, "edited": edited, "follows": bool(own) and not command.get("config")}}
