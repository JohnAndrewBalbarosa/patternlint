"""Cuts the articles short, adds the images and packs one page."""
from sub_controllers.articles.cut_text import cut_text
from sub_controllers.articles.images.main import run as pick_captions
from sub_controllers.articles.pack_page import pack_page


def run(articles: list[dict], captions: dict[str, str]) -> str:
    chosen = pick_captions([article["image"] for article in articles], captions)
    return pack_page([cut_text(article["text"], 60) for article in articles], chosen)
