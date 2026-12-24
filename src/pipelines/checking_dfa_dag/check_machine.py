"""The DFA: states, transitions, and loops only at the top."""
import re

from machine.job import Finding
from shared.nodes.dag_project import DagProject, snake


def reach(start: set[str], arrows: set[tuple[str, str]]) -> set[str]:
    seen, waiting = set(start), list(start)
    while waiting:
        at = waiting.pop()
        for a, b in arrows:
            if a == at and b not in seen:
                seen.add(b)
                waiting.append(b)
    return seen


def check_machine(project: DagProject) -> list[Finding]:
    found, states = [], project.states
    stops = set(project.settings["terminal"]) | set(project.settings["parked"])
    folders = {snake(state): state for state in states}
    for state, (path, line) in states.items():
        if state in stops:
            continue
        if not re.fullmatch(r"[A-Z][a-z]*ing([A-Z][a-z0-9]*)*", state):
            found.append(Finding("dag/state-name", path, line, f"'{state}' is not PascalCase starting with an -ing word"))
        if snake(state) not in project.pipelines:
            found.append(Finding("dag/state-no-pipeline", path, line, f"{state} has no pipelines/{snake(state)}/"))
    for name, files in project.pipelines.items():
        if states and name not in folders:
            found.append(Finding("dag/pipeline-no-state", next(iter(files.values())).path, 1, f"pipelines/{name} has no state"))
    mains = [u for u in project.units if project.roles[u.path] == "main"]
    gate = next((u for u in project.units if u.path.startswith("machine/") and u.stem == "gate"), None)
    for unit in project.units:
        role = project.roles[unit.path]
        if role != "main":
            found += [Finding("dag/state-loop", unit.path, line, "loops over states") for line in unit.state_loops]
        if role not in ("main", "machine", "other", "client", "index"):
            found += [Finding("dag/transition-outside-gate", unit.path, line, f"names State.{state}")
                      for state, line in unit.state_uses if state in states]
    if mains and states:
        named = {state for main in mains for state, _ in main.state_uses}
        found += [Finding("dag/state-not-in-main", mains[-1].path, 1, f"main never names {state}")
                  for state in states if state not in named | stops]
    for unit in filter(None, (*mains, gate)):
        found += [Finding("dag/catch-all", unit.path, line, "a catch-all hides forgotten states") for line in unit.catch_alls]
    return found + check_gate(states, stops, gate, first_state(mains, states))


def first_state(mains: list, states: dict) -> str:
    """The state main starts in, or else the first one in the list."""
    starts = [m[1] for main in mains for m in re.finditer(r"\bstate\b[^=\n]*=[^=\n>]*?\bState(?:::|\.)(\w+)", main.text)]
    return next((name for name in [*starts, *states] if name in states), "")


def check_gate(states: dict, stops: set[str], gate, first: str) -> list[Finding]:
    if not gate or not states:
        return []
    found, terminal = [], stops
    if not gate.transitions:                        # written in a way we cannot follow: only check that names appear
        named = {state for state, _ in gate.state_uses}
        return [Finding("dag/state-not-in-gate", gate.path, 1, f"the gate never names {state}") for state in states if state not in named]
    arrows = {(a, b) for a, _, b in gate.transitions}
    leaving = {a for a, _ in arrows}
    reached = reach({first}, arrows)
    ending = reach(terminal & set(states), {(b, a) for a, b in arrows})
    for state in states:
        if state not in leaving | terminal:
            found.append(Finding("dag/state-not-in-gate", gate.path, 1, f"{state} has no transition out"))
        elif state not in ending:
            found.append(Finding("dag/state-dead-end", gate.path, 1, f"{state} can never reach {' or '.join(sorted(terminal))}"))
        if state not in reached:
            found.append(Finding("dag/state-unreachable", gate.path, 1, f"no path from {first} to {state}"))
    return found
