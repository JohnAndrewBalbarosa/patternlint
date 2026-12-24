"""One level deeper: the captions of the images."""
from data_sources.disk import read_json


def read_captions() -> dict[str, str]:
    return read_json("captions")
