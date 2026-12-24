"""Loads what is there now."""
from ports.read import ReadPort


def load_installation(read: ReadPort) -> dict:
    return read.installation()
