"""Gets the readers and packs one letter for each."""
from sub_controllers.readers.pack_letter import pack_letter
from sub_gateways.readers.main import load, save


def run(page: str) -> int:
    letters = {reader["name"]: pack_letter(reader["name"], page) for reader in load("readers")}
    save("letters", letters)
    return len(letters)
