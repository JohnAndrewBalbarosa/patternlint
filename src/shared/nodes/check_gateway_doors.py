"""Both ends exist and every group has a main."""
from machine.job import Finding
from shared.nodes.gateway_project import GatewayProject


def check_gateway_doors(project: GatewayProject) -> list[Finding]:
    found, settings = [], project.settings
    sides = {place.side for place in project.places.values()}
    for side, name in (("main-controller", settings["main_controller"]), ("main-gateway", settings["main_gateway"])):
        if side not in sides:
            found.append(Finding("cg/missing-main", name, 1, f"{name}/ does not exist"))
    groups = {"controller": {}, "gateway": {}}
    for path, place in project.places.items():
        if place.side in groups:
            groups[place.side].setdefault(place.group, []).append((path, place))
    for side in groups.values():
        for group, files in side.items():
            if not any(place.is_main for _, place in files):
                found.append(Finding("cg/sub-no-main", files[0][0], 1, f"group {group} has no main"))
    return found
