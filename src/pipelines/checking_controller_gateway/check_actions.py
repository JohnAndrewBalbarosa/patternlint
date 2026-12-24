"""Controllers hold data and order. Only gateways open connections and act."""
from machine.job import Finding
from shared.nodes.find_vendor import find_vendor
from shared.nodes.gateway_project import GatewayProject


def check_actions(project: GatewayProject) -> list[Finding]:
    found = []
    for unit in project.units:
        side = project.places[unit.path].side
        if side in ("main-controller", "controller"):
            found += [Finding("cg/controller-acts", unit.path, line, what) for kind, what, line in unit.effects if kind != "log"]
        if side in ("main-controller", "controller", "library"):
            for item in unit.imports:
                hit = find_vendor(item.module, project.config["vendors"])
                if hit and not item.target and not item.type_only:
                    found.append(Finding("cg/connection-outside-gateway", unit.path, item.line, f"uses {hit}"))
    return list(dict.fromkeys(found))
