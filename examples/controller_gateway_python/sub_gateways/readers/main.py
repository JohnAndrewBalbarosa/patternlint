"""Everything that is read or written for the readers."""
from data_sources.disk import read_json, write_json


def load_readers() -> list[dict]:
    return read_json("readers")


def save_letters(letters: dict[str, str]) -> None:
    write_json("letters", letters)
