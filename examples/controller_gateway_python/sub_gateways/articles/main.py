"""The data the articles group may touch."""
from main_gateway.main import open_data, write_data

DATA = frozenset({"articles", "page"})


def load(name: str):
    return open_data(name, DATA)


def save(name: str, content) -> None:
    write_data(name, content, DATA)
