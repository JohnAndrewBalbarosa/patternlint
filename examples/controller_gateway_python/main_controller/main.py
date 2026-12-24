"""The one door in: articles first, then a letter for each reader."""
from sub_controllers.articles.main import run as run_articles
from sub_controllers.readers.main import run as run_readers


def run() -> str:
    page = run_articles()
    sent = run_readers(page)
    return f"{sent} letters written to out/"
