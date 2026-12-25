"""The mirror of the code rules: a drawing becomes the same facts as code, and the same checks read them.

Only rules a drawing can show are used, see drawing_rules in config/defaults.toml. All diagrams of one file belong together."""
from dataclasses import replace

from machine.job import Drawing, Finding, Flow, Import, Unit
from shared.nodes.check_dag_arrows import check_dag_arrows
from shared.nodes.check_dag_places import check_dag_places
from shared.nodes.check_dags import check_dags
from shared.nodes.check_gateway_arrows import check_gateway_arrows
from shared.nodes.check_gateway_doors import check_gateway_doors
from shared.nodes.check_names import check_names
from shared.nodes.check_states import check_states
from shared.nodes.dag_project import dag_project
from shared.nodes.gateway_project import gateway_project
from shared.nodes.name_parts import name_parts

LANGUAGES = {"py": "python", "rs": "rust", "ts": "typescript", "tsx": "typescript"}
FLOWS = {"py": "flow", "rs": "mod", "ts": "flow", "tsx": "flow"}
NEEDS_FILES = {"dag/missing-file", "cg/missing-main", "cg/sub-no-main"}         # only when the drawing shows files at all


def ending(box: str) -> str:
    return box.rsplit(".", 1)[-1] if box.rsplit(".", 1)[-1] in LANGUAGES else ""


def unit_of(path: str) -> Unit:
    stem, tag, bad_tag = name_parts(path)
    language = LANGUAGES[ending(path)]
    return Unit(path, language, stem, tag, bad_tag, functions=((stem.replace("-", "_"), 1),))


def build_units(drawings: list[Drawing]) -> tuple[dict[str, Unit], dict[str, int]]:
    """The files the drawing talks about, and the line of each one."""
    files = [d for d in drawings if d.kind == "boxes" and any(map(ending, d.boxes))]
    steps = [d for d in drawings if d.kind == "pipeline" and d.name]
    kind = next((ending(box) for d in (*files, *steps) for box in d.boxes if ending(box)), "py")
    units, lines = {}, {}

    def add(path: str, line: int) -> str:
        units.setdefault(path, unit_of(path))
        lines.setdefault(path, line)
        return path

    for drawing in files:
        shown = [box for box in drawing.boxes if ending(box)]
        for box in shown:
            add(box, drawing.where(box))
        for a, b, line in drawing.arrows:
            if a in shown and b in shown:
                units[a] = replace(units[a], imports=(*units[a].imports, Import(b, line, b)))
    for drawing in steps:                                       # a box is a file, or only its name: pre, load_page
        folder = f"pipelines/{drawing.name}"
        path = {box: add(box if ending(box) else f"{folder}/{box}.{kind}", drawing.where(box)) for box in drawing.boxes}
        flow = add(f"{folder}/{FLOWS[kind]}.{kind}", drawing.line)
        units[flow] = replace(units[flow], flow=Flow(tuple(path.values()), tuple((path[a], path[b]) for a, b, _ in drawing.arrows)))
    for drawing in drawings:
        if drawing.kind == "states":
            state = add(f"machine/state.{kind}", drawing.line)
            units[state] = replace(units[state], states=tuple((box, drawing.where(box)) for box in drawing.boxes))
    return units, lines


def check_mirror(drawings: tuple[Drawing, ...], config: dict) -> list[Finding]:
    found, pattern = [], config.get("pattern")
    for path in dict.fromkeys(d.path for d in drawings):
        mine = [d for d in drawings if d.path == path]
        units, lines = build_units(mine)
        if not units or pattern not in ("dfa-dag", "controller-gateway"):
            continue
        shows_files = any(d.kind == "boxes" and any(map(ending, d.boxes)) for d in mine)
        checks = check_as_dag if pattern == "dfa-dag" else check_as_gateway
        for finding in checks(tuple(units.values()), config, any(d.kind == "pipeline" and d.name for d in mine)):
            if finding.rule in config["drawing_rules"] and (shows_files or finding.rule not in NEEDS_FILES):
                line = finding.line if finding.line > 1 else lines.get(finding.path, 1)
                found.append(Finding(finding.rule, path, line, f"{finding.path}: {finding.message}"))
    return list(dict.fromkeys(found))


def check_as_dag(units: tuple[Unit, ...], config: dict, shows_steps: bool) -> list[Finding]:
    project = dag_project(units, config)
    states = [f for f in check_states(project) if f.rule == "dag/state-name" or shows_steps]
    return [*check_names(units, config), *check_dag_places(project), *states, *check_dags(project), *check_dag_arrows(project)]


def check_as_gateway(units: tuple[Unit, ...], config: dict, shows_steps: bool) -> list[Finding]:
    project = gateway_project(units, config)
    return [*check_names(units, config), *check_gateway_doors(project), *check_gateway_arrows(project)]
