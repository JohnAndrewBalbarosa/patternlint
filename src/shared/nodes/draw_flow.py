"""The workflow as text or JSON, read from the code: machine and DAGs, or the drill-down tree."""
import json
import re

from machine.job import Flow
from shared.nodes.dag_project import dag_project, snake
from shared.nodes.gateway_project import gateway_project


def layers(flow: Flow) -> list[list[str]]:
    """Steps grouped by longest path. Steps in one group do not need each other, so they can run at the same time."""
    level = dict.fromkeys(flow.nodes, 0)
    for _ in flow.nodes:
        for a, b in flow.edges:
            level[b] = max(level[b], min(level[a] + 1, len(level) - 1))
    return [[n for n in flow.nodes if level[n] == depth] for depth in sorted(set(level.values()))]


def draw_flow(units: tuple, config: dict, as_json: bool) -> str:
    return (dag_flow if config["pattern"] == "dfa-dag" else gateway_flow)(units, config, as_json)


def dag_flow(units, config, as_json) -> str:
    project = dag_project(units, config)
    gate = next((u for u in units if u.path.startswith("machine/") and u.stem == "gate"), None)
    steps = gate.transitions if gate else ()
    flows = {name: files["flow"].flow for name, files in project.pipelines.items() if "flow" in files and files["flow"].flow}
    if as_json:
        return json.dumps({"states": list(project.states), "transitions": steps, "pipelines": {
            name: {"nodes": flow.nodes, "edges": flow.edges, "layers": layers(flow)} for name, flow in flows.items()}}, indent=1)
    text = []
    for state in project.states:
        out = ", ".join(f"{outcome} -> {to}" for a, outcome, to in steps if a == state)
        text.append(f"{state}" + (f":  {out}" if out else ""))
        if snake(state) in flows:
            rows = [" | ".join(n.rsplit("/", 1)[-1].split(".")[0] for n in row) for row in layers(flows[snake(state)])]
            text += ["    " + "  ->  ".join(rows)]
    return "\n".join(text)


def real_calls(units: tuple, project) -> set[tuple[str, str]]:
    """(owner, owner) for every call between two levels that is really in the code."""
    owner = lambda path: project.places[path].owner
    by_path, calls = {unit.path: unit for unit in units}, set()
    for unit in units:
        for item in unit.imports:
            if item.target in by_path and item.used and not item.type_only and owner(unit.path):
                # a folder without its own main, like data_sources/, only passes its groups on: main -> data_sources -> its groups
                calls |= {(owner(unit.path), owner(path)) for path in [item.target, *passed_on(unit, item, by_path[item.target])]}
    return {(a, b) for a, b in calls if b and a != b}


def passed_on(unit, item, door) -> list[str]:
    """The files behind a name that comes out of an __init__.py: only the ones this name stands for."""
    if door.stem != "__init__":
        return []
    wanted = item.module.rsplit(".", 1)[-1]
    if wanted in {name for name, _ in door.functions}:              # written in the __init__ itself: it uses what it imports
        return [i.target for i in door.imports if i.target and i.used and not i.type_only]
    return [i.target for i in door.imports if i.target and not i.type_only and (
        item.name == "*" or i.name == wanted or re.search(rf"\b{re.escape(item.name)}\s*\.\s*{re.escape(i.name)}\b", unit.text))]


def gateway_flow(units, config, as_json) -> str:
    project = gateway_project(units, config)
    sides = {side: sorted({p.owner for p in project.places.values() if p.side == side}) for side in ("controller", "gateway")}
    calls = real_calls(units, project)
    if as_json:
        return json.dumps(sides | {"calls": sorted(calls)}, indent=1)
    top_in, top_out = project.settings["main_controller"], project.settings["main_gateway"]
    mark = lambda a, b: "->" if (a, b) in calls else ".."
    text = [f"{top_in}  {mark(top_in, top_out)}  {top_out}     (-> is a call in the code, .. is only promised by the folder names)"]
    for side, top in (("controller", top_in), ("gateway", top_out)):
        text += ["", top]
        for owner in sides[side]:
            above = owner.rsplit("/", 1)[0]
            text.append("  " * owner.count("/") + f"{mark(above if above in sides[side] else top, owner)}  {owner.rsplit('/', 1)[-1]}")
    return "\n".join(text)
