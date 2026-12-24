"""The data the readers group may touch."""
from main_gateway.main import open_data, write_data

DATA = frozenset({"readers", "letters"})


def load(name: str):
    return open_data(name, DATA)


def save(name: str, content) -> None:
    write_data(name, content, DATA)
