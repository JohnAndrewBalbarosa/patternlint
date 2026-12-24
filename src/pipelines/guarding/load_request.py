"""Loads what Claude is about to run, as Claude Code describes it to a hook."""
from ports.read import ReadPort


def load_request(read: ReadPort) -> dict[str, str]:
    try:
        given = read.hook_input()
    except ValueError:                      # not from Claude Code, so there is no command to stop
        given = {}
    return {"command": (given.get("tool_input") or {}).get("command") or "", "folder": given.get("cwd") or "."}
