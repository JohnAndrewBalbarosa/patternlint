"""Reads the files back and compares them with what should be there."""
import json


def check_installation(now: dict, options: dict) -> list[tuple[str, bool]]:
    settings, link = json.loads(now["settings"]), now["link"]
    ours = {hook["command"].split(" ")[-1] for groups in settings.get("hooks", {}).values() for group in groups
            for hook in group.get("hooks", []) if hook.get("command", "").startswith(link + " ")}
    if options["command"] == "uninstall":
        return [("hooks are gone", not ours), ("skill is gone", not now["installed_skill"]), ("command is gone", now["link_taken"] or not now["link_target"])]
    return [
        (f"command {link}", now["link_target"] == f"{now['package']}/bin/patternlint"),
        (f"skill in {now['claude']}/skills/patternlint", now["installed_skill"] == now["skill"] != ""),
        ("hooks for edits, end of turn and git", ours == {"hook", "gate"}),
    ]
