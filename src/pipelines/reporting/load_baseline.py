"""Loads the problems this project already accepted."""
from ports.read import ReadPort


def load_baseline(result, read: ReadPort) -> tuple[str, ...]:
    if "project" not in result.config or result.options.get("no_baseline") or result.options.get("save_baseline"):
        return ()
    return read.baseline(result.config["project"])
