"""Puts texts and captions together."""


def pack_page(texts: list[str], captions: list[str]) -> str:
    return "\n\n".join(f"{text}\n[{caption}]" for text, caption in zip(texts, captions))
