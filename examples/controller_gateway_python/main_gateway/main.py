"""The one door out: every read and write passes here, and only by a name on the list."""
from data_sources.disk import read_json, write_json

DATA_NAMES = frozenset({"articles", "captions", "readers", "page", "letters"})


def check_name(name: str, allowed: frozenset[str]) -> None:
    if name not in DATA_NAMES or name not in allowed:
        raise PermissionError(f"this group may not touch {name}")


def open_data(name: str, allowed: frozenset[str]):
    check_name(name, allowed)
    return read_json(name)


def write_data(name: str, content, allowed: frozenset[str]) -> None:
    check_name(name, allowed)
    write_json(name, content)
