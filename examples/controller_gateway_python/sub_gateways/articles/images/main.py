"""The data the images may touch."""
from main_gateway.main import open_data

DATA = frozenset({"captions"})


def load(name: str):
    return open_data(name, DATA)
