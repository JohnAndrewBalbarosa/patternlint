"""Loads the UML files that were asked for, each with the settings of the project it is in."""
from ports.read import ReadPort
from shared.nodes.merge_settings import merge_settings


def load_drawings(asked: dict, read: ReadPort) -> list[tuple[dict, dict[str, str]]]:
    """[(settings, {path: text})], one for every project, because a folder can hold projects with different patterns."""
    groups = {}
    for path, text in read.drawings(asked["path"]).items():
        place, own = read.project_config(read.folder_of(asked["path"], path), None)
        if place == asked["config"]["project"] or not own:
            groups.setdefault("", (asked["config"], {}))[1][path] = text
        else:
            groups.setdefault(place, (merge_settings(asked["config"] | {"pattern": ""}, own), {}))[1][path] = text
    return list(groups.values())
