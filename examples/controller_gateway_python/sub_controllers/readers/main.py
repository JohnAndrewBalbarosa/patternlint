"""Packs one letter for each reader."""
from sub_controllers.readers.pack_letter import pack_letter


def run(readers: list[dict], page: str) -> dict[str, str]:
    return {reader["name"]: pack_letter(reader["name"], page) for reader in readers}
