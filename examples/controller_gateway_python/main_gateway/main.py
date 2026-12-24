"""The one door out: collects what the sub-gateways offer, and nothing else can be loaded or saved."""
from sub_gateways.articles.main import load_articles, load_captions, save_page
from sub_gateways.readers.main import load_readers, save_letters

LOAD = {"articles": load_articles, "captions": load_captions, "readers": load_readers}
SAVE = {"page": save_page, "letters": save_letters}


def load(name: str):
    return LOAD[name]()


def save(name: str, content) -> None:
    SAVE[name](content)
