"""The same workflow as PlantUML text, so a program can read it."""
from machine.job import Unit
from shared.nodes.check_connections import arrows
from shared.nodes.dag_project import dag_project, snake
from shared.nodes.draw_flow import real_calls
from shared.nodes.gateway_project import gateway_project


def name_of(path: str) -> str:
    """a/b_c.py and a_b/c.py must not become the same name, so each sign has its own spelling."""
    return "".join(c if c.isalnum() else {"_": "__", "/": "_s", ".": "_d"}.get(c, f"_x{ord(c)}") for c in path)


def draw_uml(units: tuple[Unit, ...], config: dict) -> str:
    drawing = machine_uml(units, config) if config["pattern"] == "dfa-dag" else cascade_uml(units, config)
    files = ["@startuml files", *(f'component "{u.path}" as {name_of(u.path)}' for u in units),
             *(f"{name_of(a)} --> {name_of(b)}" for a, targets in arrows(units).items() for b in sorted(targets)), "@enduml"]
    return "\n".join([*drawing, "", *files]) + "\n"


def machine_uml(units, config) -> list[str]:
    project = dag_project(units, config)
    gate = next((u for u in units if u.path.startswith("machine/") and u.stem == "gate"), None)
    lines, states = ["@startuml machine"], list(project.states)
    lines += [f"[*] --> {states[0]}"] if states else []
    steps = [(a, outcome, b) for a, outcome, b in (gate.transitions if gate else ()) if a in states and b in states]
    drawn = {*states[:1], *project.settings["terminal"], *(state for a, _, b in steps for state in (a, b))}
    lines += [f"state {s}" for s in states if s not in drawn]           # no arrow, but it is there
    lines += [f"{a} --> {b} : {outcome}" for a, outcome, b in steps]
    lines += [f"{s} --> [*]" for s in states if s in project.settings["terminal"]] + ["@enduml"]
    for state in states:
        flow = project.pipelines.get(snake(state), {}).get("flow")
        if flow and flow.flow:
            lines += ["", f"@startuml {snake(state)}", *(f'component "{n}" as {name_of(n)}' for n in flow.flow.nodes),
                      *(f"{name_of(a)} --> {name_of(b)}" for a, b in flow.flow.edges), "@enduml"]
    return lines


def cascade_uml(units, config) -> list[str]:
    project = gateway_project(units, config)
    calls = sorted(real_calls(units, project))
    owners = sorted({owner for call in calls for owner in call})
    return ["@startuml levels", *(f'component "{o}" as {name_of(o)}' for o in owners),
            *(f"{name_of(a)} --> {name_of(b)}" for a, b in calls), "@enduml"]
