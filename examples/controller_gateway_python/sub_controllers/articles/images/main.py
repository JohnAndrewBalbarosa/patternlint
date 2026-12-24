"""One level deeper: only the articles group knows that images exist."""
from sub_gateways.articles.images.main import load


def run(names: list[str]) -> list[str]:
    captions = load("captions")
    return [captions.get(name, name) for name in names]
