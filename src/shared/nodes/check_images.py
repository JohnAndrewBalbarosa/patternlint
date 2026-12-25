"""The picture next to a UML file shows the same boxes: plan.svg belongs to plan.puml. Arrows inside a picture are not read."""
import re
from html import unescape

from machine.job import Drawing, Finding


def squeeze(text: str) -> str:
    return re.sub(r"\s+", "", unescape(re.sub(r"<[^>]*>", "", text)))


def check_images(drawings: tuple[Drawing, ...], texts: dict[str, str]) -> list[Finding]:
    found = []
    for path, svg in texts.items():
        if not path.endswith(".svg"):
            continue
        boxes = {box: drawing.path for drawing in drawings if drawing.path.rsplit(".", 1)[0] == path[:-4] for box in drawing.boxes}
        words = squeeze("".join(re.findall(r"<text\b.*?</text>|<foreignObject\b.*?</foreignObject>", svg, re.S)))
        if boxes and not words:
            found.append(Finding("uml/not-checked", path, 1, "this picture has no text to compare with the UML file"))
        elif missing := [box for box in boxes if squeeze(box) not in words]:
            found.append(Finding("uml/image-differs", path, 1, f"does not show {', '.join(missing[:4])}"
                                 + (f" and {len(missing) - 4} more" if len(missing) > 4 else "") + f" from {boxes[missing[0]]}"))
    return found
