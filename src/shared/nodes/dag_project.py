"""The view of a project that every DFA + DAG check reads: each file with its role."""
import re
from dataclasses import dataclass

from machine.job import Unit, Visuals

MAIN = ("main", "lib", "__main__")
FLOW = ("flow", "mod", "index")


@dataclass(frozen=True)
class DagProject:
    units: tuple[Unit, ...]
    config: dict
    settings: dict                      # the [dfa-dag] part
    roles: dict[str, str]               # path -> role
    pipelines: dict[str, dict[str, Unit]]   # folder -> {stem: file}
    states: dict[str, tuple[str, int]]  # state -> (file, line)
    one_at_a_time: dict[str, str]
    visuals: Visuals | None = None
    plans: dict[str, str] | None = None


def snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def role_of(unit: Unit) -> str:
    """main | machine | table | flow | pre | node | post | shared-node | effect | port | adapter | mediator | client | other"""
    *folders, _ = unit.path.split("/")
    if not folders:
        return "main" if unit.stem in MAIN else "other"
    if unit.stem == "__init__" or (unit.stem in ("mod", "index") and not (folders[0] == "pipelines" and len(folders) == 2)):
        return "index"
    if folders[0] == "pipelines":
        return "flow" if unit.stem in FLOW else unit.stem if unit.stem in ("pre", "post") else "node"
    if folders[0] == "shared":
        return {"nodes": "shared-node", "effects": "effect"}.get(folders[1] if len(folders) > 1 else "", "other")
    if folders == ["machine"] and unit.stem == "pipelines":
        return "table"
    return {"machine": "machine", "ports": "port", "adapters": "adapter", "mediators": "mediator",
            "clients": "client"}.get(folders[0], "other")


def dag_project(units: tuple[Unit, ...], config: dict, visuals: Visuals | None = None,
                plans: dict[str, str] | None = None) -> DagProject:
    roles = {unit.path: role_of(unit) for unit in units}
    pipelines: dict[str, dict[str, Unit]] = {}
    for unit in units:
        folders = unit.path.split("/")
        if folders[0] == "pipelines" and len(folders) == 3 and roles[unit.path] != "index":
            pipelines.setdefault(folders[1].replace("-", "_"), {})["flow" if roles[unit.path] == "flow" else unit.stem] = unit
    states = {name: (unit.path, line) for unit in units if unit.path.startswith("machine/") for name, line in unit.states}
    single = {"main": "main runs the machine, one state after another", "post": "post acts on the outside, in order",
              "effect": "effects act on the outside, in order"}
    return DagProject(units, config, config["dfa-dag"], roles, pipelines, states,
                      {path: single[role] for path, role in roles.items() if role in single}, visuals, plans)
