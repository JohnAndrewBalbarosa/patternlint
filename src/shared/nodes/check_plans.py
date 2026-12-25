"""Everything there is to say about a set of UML files and their pictures."""
from machine.job import Finding
from shared.nodes.check_drawings import check_drawings
from shared.nodes.check_images import check_images
from shared.nodes.check_mirror import check_mirror
from shared.nodes.parse_uml import parse_uml


def check_plans(texts: dict[str, str], config: dict) -> list[Finding]:
    drawings = parse_uml(texts)
    return [*check_drawings(drawings, config), *check_mirror(drawings, config), *check_images(drawings, texts)]
