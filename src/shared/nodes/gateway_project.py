"""The view of a project that every controller + gateway check reads: each file with its side, group and level."""
import fnmatch
from dataclasses import dataclass

from machine.job import Unit, Visuals


@dataclass(frozen=True)
class Place:
    side: str               # main-controller | controller | main-gateway | gateway | source | shared | entry | library
    owner: str = ""         # deepest folder with a main, like sub_controllers/content/media
    group: str = ""         # its top group without the side, like content
    is_main: bool = False   # the door of that owner


@dataclass(frozen=True)
class GatewayProject:
    units: tuple[Unit, ...]
    config: dict
    settings: dict                  # the [controller-gateway] part
    places: dict[str, Place]
    one_at_a_time: dict[str, str]
    visuals: Visuals | None = None
    plans: dict[str, str] | None = None


def place_of(unit: Unit, doors: set[str], settings: dict) -> Place:
    *folders, _ = unit.path.split("/")
    is_door = unit.stem in ("main", "__init__", "controller", "gateway")
    if not folders:
        entry = any(fnmatch.fnmatch(unit.stem, pattern) for pattern in settings["entries"]) or unit.stem == "__init__"
        return Place("entry" if entry else "library", unit.stem, unit.stem)
    if folders[0] == settings["main_controller"]:
        return Place("main-controller", folders[0], "", is_door)
    if folders[0] == settings["main_gateway"]:
        return Place("main-gateway", folders[0], "", is_door)
    for side, top in (("controller", settings["sub_controllers"]), ("gateway", settings["sub_gateways"])):
        if folders[0] != top:
            continue
        if set(folders) & set(settings["shared"]):
            return Place("shared")
        levels = ["/".join(folders[:depth]) for depth in range(2, len(folders) + 1)]
        owners = [level for level in levels if level in doors]
        if not owners:
            return Place("entry" if unit.stem == "__init__" else side, "/".join(folders[:2]), "/".join(folders[1:2]))
        return Place(side, owners[-1], owners[0].split("/", 1)[1], is_door and "/".join(folders) == owners[-1])
    if set(folders) & set(settings["shared"]):
        return Place("shared")
    return Place("source" if folders[0] in settings["sources"] else "library", folders[0], folders[0])


def gateway_project(units: tuple[Unit, ...], config: dict, visuals: Visuals | None = None,
                    plans: dict[str, str] | None = None) -> GatewayProject:
    settings = config["controller-gateway"]
    doors = {unit.path.rsplit("/", 1)[0] for unit in units if unit.stem in ("main", "controller", "gateway") and "/" in unit.path}
    places = {unit.path: place_of(unit, doors, settings) for unit in units}
    single = {path: "gateways act on the outside, in order" for path, p in places.items() if p.side in ("main-gateway", "gateway")}
    return GatewayProject(units, config, settings, places, single, visuals, plans)
