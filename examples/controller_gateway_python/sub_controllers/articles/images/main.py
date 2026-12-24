"""One level deeper: only the articles group knows that images exist."""


def run(names: list[str], captions: dict[str, str]) -> list[str]:
    return [captions.get(name, name) for name in names]
