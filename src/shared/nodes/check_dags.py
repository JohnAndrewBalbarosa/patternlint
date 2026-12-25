"""Inside a state: a DAG from pre to post, one node per file."""
from machine.job import Finding, Unit
from shared.nodes.dag_project import DagProject, snake


def on_cycle(edges: tuple[tuple[str, str], ...]) -> set[str]:
    """Take away steps with no input until nothing changes. What is left sits on or after a cycle; do both ends."""
    left = {node for edge in edges for node in edge}
    changed = True
    while changed:
        inner = [(a, b) for a, b in edges if a in left and b in left]
        keep = {a for a, _ in inner} & {b for _, b in inner}
        changed, left = keep != left, keep
    return left


def check_dags(project: DagProject) -> list[Finding]:
    found = []
    by_path = {unit.path: unit for unit in project.units}
    through_mediator = {i.target for u in project.units if project.roles[u.path] == "mediator" for i in u.imports}
    verbs = set(project.settings["verbs"])
    for unit in project.units:
        role, stem = project.roles[unit.path], unit.stem.replace("-", "_")
        if role in ("pre", "node", "post", "shared-node") and not unit.error:
            # TypeScript writes check-channel.ts and checkChannel()
            named = [snake(name) if unit.lang == "typescript" and name[0].islower() else name for name, _ in unit.functions]
            if role in ("node", "pre", "post") and stem not in named and not (role != "node" and "run" in named):
                found.append(Finding("dag/node-function", unit.path, 1, f"no function named {unit.stem}"))
        if role == "node" and (stem.split("_")[0] not in verbs or "_" not in stem):
            found.append(Finding("dag/node-verb", unit.path, 1, f"'{unit.stem}' is not verb_noun"))
        if role == "effect" and stem.split("_")[0] not in verbs | set(project.settings["effect_verbs"]):
            found.append(Finding("dag/node-verb", unit.path, 1, f"'{unit.stem}' is not verb_noun"))
    for name, files in project.pipelines.items():
        flow = files.get("flow")
        if flow and flow.flow and not flow.error:
            found += check_flow(flow, files, through_mediator, by_path)
    return found


def check_flow(unit: Unit, files: dict[str, Unit], through_mediator: set, by_path: dict[str, Unit]) -> list[Finding]:
    flow, found = unit.flow, []
    found += [Finding("dag/flow-decides", unit.path, line, f"has {what}") for what, line in flow.decisions]
    circle = on_cycle(flow.edges) | {a for a, b in flow.edges if a == b}
    if circle:
        found.append(Finding("dag/flow-cycle", unit.path, 1, "these steps feed each other: " + ", ".join(sorted(circle))))
    for stem, step in files.items():
        if stem != "flow" and step.path not in flow.nodes and step.path not in through_mediator:
            found.append(Finding("dag/node-not-wired", step.path, 1, f"{unit.path} never calls {stem}"))
    post = files.get("post")
    if post and post.path in flow.nodes:
        reaching, grew = {post.path}, True
        while grew:
            more = {a for a, b in flow.edges if b in reaching} | reaching
            grew, reaching = more != reaching, more
        found += [Finding("dag/node-not-reaching-post", unit.path, 1, f"the result of {node} is never used by post")
                  for node in flow.nodes if node not in reaching]
    for node, line in flow.threaded:
        if by_path[node].tag != "threadsafe":
            found.append(Finding("dag/parallel-unsafe", unit.path, line, f"starts {node} in a thread"))
    return found
