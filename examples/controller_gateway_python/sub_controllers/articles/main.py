"""Gets the articles, cuts them short, adds the images and packs one page."""
from sub_controllers.articles.cut_text import cut_text
from sub_controllers.articles.images.main import run as run_images
from sub_controllers.articles.pack_page import pack_page
from sub_gateways.articles.main import load, save


def run() -> str:
    articles = load("articles")
    captions = run_images([article["image"] for article in articles])
    page = pack_page([cut_text(article["text"], 60) for article in articles], captions)
    save("page", page)
    return page
