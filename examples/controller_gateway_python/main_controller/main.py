"""The whole workflow, and the only file that crosses over to the gateway."""
from main_gateway.main import load, save
from sub_controllers.articles.main import run as pack_articles
from sub_controllers.readers.main import run as pack_letters


def run() -> str:
    page = pack_articles(load("articles"), load("captions"))
    save("page", page)
    letters = pack_letters(load("readers"), page)
    save("letters", letters)
    return f"{len(letters)} letters written to out/"
