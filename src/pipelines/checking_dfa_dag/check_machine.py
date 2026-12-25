"""The DFA: states, transitions, and loops only at the top."""
import re

from machine.job import Finding
from shared.nodes.dag_project import DagProject, snake
from shared.nodes.find_skips import find_skips, first_state, reach


def check_machine(project: DagProject) -> list[Finding]:
    found, states = [], project.states
    stops = set(project.settings["terminal"]) | set(project.settings["parked"])
    mains = [u for u in project.units if project.roles[u.path] == "main"]
    gate = next((u for u in project.units if u.path.startswith("machine/") and u.stem == "gate"), None)
    for unit in project.units:
        role = project.roles[unit.path]
        if role != "main":
            found += [Finding("dag/state-loop", unit.path, line, "loops over states") for line in unit.state_loops]
        if role not in ("main", "machine", "table", "other", "client", "index"):
            found += [Finding("dag/transition-outside-gate", unit.path, line, f"names State.{state}")
                      for state, line in unit.state_uses if state in states]
    table = next((u for u in project.units if project.roles[u.path] == "table"), None)
    if table and states:
        named = {state for state, _ in table.state_uses}
        found += [Finding("dag/state-not-in-table", table.path, 1, f"{state} has no pipeline here")
                  for state in states if state not in named | stops]
        found += [Finding("dag/state-wrong-pipeline", table.path, table.text.count("\n", 0, at) + 1, f"{state} runs {call}, not {snake(state)}")
                  for state, call, at in pairs(table.text)
                  if state in states and state not in stops and snake(state) not in map(snake, re.findall(r"\w+", call))]
    for unit in filter(None, (*mains, table, gate)):
        found += [Finding("dag/catch-all", unit.path, line, "a catch-all hides forgotten states") for line in unit.catch_alls]
    return found + check_gate(states, stops, gate, first_state(mains, states), set(project.settings["terminal"]))


def pairs(text: str) -> list[tuple[str, str, int]]:
    """State and what stands next to it, from a dict (State.Drafting: drafting) or a match (State::Drafting => drafting::..)."""
    return [(m[1], m[2].strip(), m.start()) for m in
            re.finditer(r"\bState(?:::|\.)([A-Z]\w*)[ \t]*\]?[ \t]*(?::|=>)[ \t]*\{?[ \t]*([^,{}\n]*\w)", text)]


def check_gate(states: dict, stops: set[str], gate, first: str, ends: set[str]) -> list[Finding]:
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
    for a, between, c in find_skips(arrows, {first}, ends):
        found.append(Finding("dag/state-shortcut", gate.path, line_of(gate.text, a, c),
                             f"{a} goes straight to {c}, but {', '.join(between)} already leads there"))
    return found


def line_of(text: str, a: str, b: str) -> int:
    """The line with both states, or else the first one that names the state it leaves."""
    lines = text.split("\n")
    named = lambda line, state: re.search(rf"\bState(?:::|\.){state}\b", line)
    both = (number for number, line in enumerate(lines, 1) if named(line, a) and named(line, b))
    return next(both, next((number for number, line in enumerate(lines, 1) if named(line, a)), 1))
