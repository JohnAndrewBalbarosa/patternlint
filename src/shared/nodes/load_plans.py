"""Loads the drawings people made in the pictures folder. graph.* comes from the code, and the code has its own rules."""
from ports.read import ReadPort


def load_plans(project: str, folder: str, read: ReadPort) -> dict[str, str]:
    return {f"{folder}/{name}": text for name, text in read.drawings(f"{project}/{folder}").items() if not name.startswith("graph.")}
