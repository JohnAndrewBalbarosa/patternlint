"""Loads the source files, from src/ when the code lives there."""
from ports.read import ReadPort

MAINS = ("src/main.", "src/lib.", "src/__main__.", "src/index.")


def load_files(config: dict, read: ReadPort) -> dict[str, str]:
    root = config["project"] + ("/" + config["root"] if config["root"] else "")
    files = read.source_files(root, tuple(config["exclude"]))
    if not config["root"] and any(path.startswith(MAINS) for path in files):
        return {path.removeprefix("src/"): text for path, text in files.items() if path.startswith("src/")}
    return files
