"""Direct connections go through a mediator, and only the mediator knows both sides."""
import re

from machine.job import Finding
from shared.nodes.dag_project import DagProject

REASON = re.compile(r"(?:#|//|/\*|\*|\"\"\").*?\bdirect:\s*\S+\s*<->\s*\S+?:\s+\w", re.IGNORECASE)
SIDES = {"node", "shared-node", "effect", "adapter"}


def check_mediators(project: DagProject) -> list[Finding]:
    found, by_path = [], {unit.path: unit for unit in project.units}
    for unit in project.units:
        role = project.roles[unit.path]
        if (role == "mediator") != unit.stem.endswith("_mediator") and role != "index":
            found.append(Finding("dag/mediator-name", unit.path, 1, f"'{unit.stem}' in {unit.path.rsplit('/', 1)[0]}/"))
        if role != "mediator":
            continue
        sides = sorted({i.target for i in unit.imports if project.roles.get(i.target) in SIDES})
        if len(sides) < 2:
            found.append(Finding("dag/mediator-sides", unit.path, 1, f"connects {len(sides)} file"))
        if not any(REASON.search(line) for line in unit.text.split("\n")[:10]):
            found.append(Finding("dag/mediator-no-reason", unit.path, 1, "no 'direct: a <-> b: reason' comment at the top"))
        for side in sides:
            for item in by_path[side].imports:
                if item.target == unit.path or (item.target in sides and item.target != side):
                    found.append(Finding("dag/side-knows-side", side, item.line, f"imports {item.target}"))
    return found
