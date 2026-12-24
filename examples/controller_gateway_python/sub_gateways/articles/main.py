"""Everything that is read or written for the articles. The main gateway picks it up from here."""
from data_sources.disk import read_json, write_json
from sub_gateways.articles.images.main import read_captions


def load_articles() -> list[dict]:
    return read_json("articles")


def load_captions() -> dict[str, str]:
    return read_captions()


def save_page(page: str) -> None:
    write_json("page", page)
