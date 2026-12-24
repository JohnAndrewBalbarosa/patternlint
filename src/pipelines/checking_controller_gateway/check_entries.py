"""Every group opens the same way, and sub-gateways only list data the main gateway has."""
from collections import Counter

from machine.job import Finding
from shared.nodes.gateway_project import GatewayProject


def check_entries(project: GatewayProject) -> list[Finding]:
    found, by_path = [], {unit.path: unit for unit in project.units}
    mains = [by_path[path] for path, place in project.places.items() if place.side == "controller" and place.is_main
             and by_path[path].stem != "__init__" and place.owner.split("/", 1)[1] == place.group]
    counts = Counter(name for unit in mains for name, _ in unit.functions)
    usual, times = max(counts.items(), key=lambda item: (item[1], item[0])) if counts else ("", 0)
    wanted = project.settings["entry_function"] or (usual if len(mains) > 2 and times * 2 > len(mains) else "")
    if wanted:
        found += [Finding("cg/entry-name", unit.path, 1, f"has no {wanted}(), the others do") for unit in mains
                  if wanted not in {name for name, _ in unit.functions}]
    known = {s for path, place in project.places.items() if place.side == "main-gateway"
             for name, strings in by_path[path].name_sets if name == "DATA_NAMES" for s in strings}
    for path, place in project.places.items():
        if known and place.side == "gateway":
            found += [Finding("cg/data-name-unknown", path, 1, f"'{s}' is not in the main gateway")
                      for name, strings in by_path[path].name_sets if name == "DATA" for s in strings if s not in known]
    return found
