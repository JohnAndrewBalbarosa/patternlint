"""Loads the dates of the pictures and of the code."""
from machine.job import Visuals
from ports.read import ReadPort


def load_visuals(config: dict, read: ReadPort) -> Visuals:
    return read.visuals(config["project"], config["visuals"]["folder"], tuple(config["exclude"]))
