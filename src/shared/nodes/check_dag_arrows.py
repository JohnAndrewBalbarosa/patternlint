"""Which role may import which role."""
from machine.job import Finding
from shared.nodes.dag_project import DagProject
from shared.nodes.find_vendor import find_vendor

PURE = {"machine", "port", "shared-node", "index"}
ALLOWED = {
    "machine": {"machine", "index"},
    "table": {"machine", "port", "flow", "index"},      # the only one that knows the pipelines
    "port": {"port", "machine", "index"},
    "flow": PURE | {"pre", "node", "post", "mediator"},
    "pre": PURE,
    "node": PURE,
    "post": PURE | {"effect", "mediator"},
    "shared-node": PURE,
    "effect": PURE | {"effect"},
    "mediator": PURE | {"node", "effect", "adapter"},
    "adapter": PURE | {"adapter"},
    "client": PURE | {"client"},
    "main": {"machine", "table", "port", "adapter", "index", "client"},
}


def adapter_mediators(project: DagProject) -> set[str]:
    """Mediators with an adapter as one of their sides. They live on the adapter side, so only main and adapters call them."""
    return {unit.path for unit in project.units if project.roles[unit.path] == "mediator"
            and any(project.roles.get(i.target) == "adapter" for i in unit.imports)}


def check_dag_arrows(project: DagProject) -> list[Finding]:
    found, outside = [], adapter_mediators(project)
    for unit in project.units:
        role = project.roles[unit.path]
        folder = unit.path.rsplit("/", 1)[0]
        for item in unit.imports:
            if not item.target:
                hit = find_vendor(item.module, project.config["vendors"])
                if hit and role not in ("adapter", "client", "other"):
                    found.append(Finding("dag/vendor-outside-adapter", unit.path, item.line, f"uses {hit}"))
                continue
            to = project.roles.get(item.target, "other")
            if role not in ALLOWED or to == "other" or item.target == unit.path:
                continue
            same_pipeline = item.target.rsplit("/", 1)[0] == folder
            if item.target in outside and role != "index":
                if role not in ("main", "adapter"):
                    found.append(Finding("dag/wrong-import", unit.path, item.line,
                                         f"{role} reaches an adapter through {item.target}, around the ports: only main or an adapter may"))
            elif role == "main" and to in ("flow", "pre", "node", "post"):
                found.append(Finding("dag/main-knows-pipeline", unit.path, item.line, f"imports {item.target}"))
            elif role in ("pre", "node", "post") and to in ("pre", "node", "post") and same_pipeline:
                found.append(Finding("dag/node-calls-node", unit.path, item.line, f"imports {item.target}"))
            elif to not in ALLOWED[role] or (role == "flow" and to in ("pre", "node", "post") and not same_pipeline):
                found.append(Finding("dag/wrong-import", unit.path, item.line, f"{role} may not import {to} {item.target}"))
    return list(dict.fromkeys(found))
