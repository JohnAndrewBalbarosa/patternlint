"""Only post lets something out."""
import re

from machine.job import Finding
from shared.nodes.dag_project import DagProject

QUIET = {"flow", "pre", "node", "shared-node", "machine", "port"}


def is_write_port(project: DagProject, by_path: dict, item) -> bool:
    """ports/write itself, or something called WritePort from the mod or index file of ports/."""
    if project.roles.get(item.target) == "port":
        return by_path[item.target].stem not in ("read", "__init__")
    return bool(item.target) and item.target.startswith("ports/") and "write" in re.split(r"\W+", item.module)[-1].lower()


def check_effects(project: DagProject) -> list[Finding]:
    found = []
    by_path = {unit.path: unit for unit in project.units}
    quiet = {path: role for path, role in project.roles.items() if role in QUIET}
    for path, role in project.roles.items():                    # a mediator called before post must be quiet too
        if role == "flow":
            quiet |= {i.target: "mediator called before post" for i in by_path[path].imports
                      if project.roles.get(i.target) == "mediator"}
    for path, role in quiet.items():
        unit = by_path[path]
        found += [Finding("dag/effect-outside-post", path, line, f"{what} in {role}") for _, what, line in unit.effects]
        if role != "port":
            found += [Finding("dag/write-port-outside-post", path, i.line, f"{role} imports {i.target}") for i in unit.imports
                      if project.roles.get(i.target) == "effect" or role != "flow" and is_write_port(project, by_path, i)]
        if role == "flow":
            found += [Finding("dag/write-port-outside-post", path, line, "hands the write port to a step that is not post")
                      for line in (unit.flow.write_uses if unit.flow else ())]
        if role in ("pre", "node"):
            found += [Finding("dag/job-changed", path, line, f"changes {what}") for what, line in unit.job_writes]
    for path, role in project.roles.items():
        if role == "post":
            calls = [by_path[i.target] for i in by_path[path].imports if project.roles.get(i.target) == "effect"]
            logs = [u for u in (by_path[path], *calls) if re.search(r"log|record", u.stem) or re.search(r"\blog(?:s|ger|ging)?\b|\blog_|\blog(?=[A-Z])", u.text)]
            if calls and not logs:
                found.append(Finding("dag/post-no-log", path, 1, "uses " + ", ".join(u.stem for u in calls)))
    return list(dict.fromkeys(found))
