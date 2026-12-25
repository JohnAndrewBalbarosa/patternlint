"""The settings of a project on top of the defaults of the tool."""

MERGED = ("severity", "visuals", "dfa-dag", "controller-gateway")


def merge_settings(tool: dict, own: dict) -> dict:
    config = tool | {k: v for k, v in own.items() if k not in MERGED} | {k: tool.get(k, {}) | own.get(k, {}) for k in MERGED}
    return config | {"exclude": [*tool["exclude"], *own.get("exclude", [])]}
