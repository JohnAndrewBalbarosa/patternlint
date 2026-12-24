"""Who may call whom: down one level, across only between the mains of one group, never up."""
from machine.job import Finding, Import
from shared.nodes.gateway_project import GatewayProject, Place

CONTROLLERS, GATEWAYS = ("main-controller", "controller"), ("main-gateway", "gateway")


def below(place: Place, parent: Place) -> bool:
    return parent.side == "main-controller" and place.side == "controller" or place.owner.startswith(parent.owner + "/")


def broken_rule(a: Place, b: Place) -> tuple[str, str] | None:
    """The rule this arrow breaks and why, or None."""
    if a.side == "shared" and b.side in CONTROLLERS + GATEWAYS:
        return "cg/library-up", f"shared code calls a {b.side.replace('-', ' ')}"
    if a.side in ("entry", "shared") or b.side in ("shared", "entry") or a.owner == b.owner:
        return None
    if a.side in GATEWAYS and b.side in CONTROLLERS:
        return "cg/gateway-calls-controller", "a gateway calls a controller"
    if a.side in ("library", "source"):
        if b.side in CONTROLLERS + GATEWAYS:
            return "cg/library-up", f"library {a.owner} calls a {b.side.replace('-', ' ')}"
        return ("cg/library-cross", f"library {a.owner} calls library {b.owner}") if b.side == a.side == "library" else None
    if a.side in CONTROLLERS and b.side in GATEWAYS:
        if a.side == "main-controller":
            return None if b.side == "main-gateway" else ("cg/skip-level", "the main controller opens a sub-gateway itself")
        if b.side == "main-gateway":
            return "cg/skip-level", "a sub-controller goes past its own sub-gateway to the main gateway"
        if a.group != b.group:
            return "cg/wrong-gateway", f"group {a.group} uses the gateway of {b.group}"
        return None if a.is_main and b.is_main else ("cg/core-to-core", "only the main files may cross to the gateway side")
    if a.side == b.side and a.side in ("controller", "gateway") and a.group != b.group:
        return "cg/cross-group", f"group {a.group} calls group {b.group}"
    if a.side in CONTROLLERS and b.side in CONTROLLERS or a.side == b.side == "gateway":
        if below(a, b):
            return "cg/upward-import", f"calls {b.owner}, which is above it"
        if below(b, a):
            direct = b.owner.count("/") == a.owner.count("/") + 1 or a.side == "main-controller" and b.owner.endswith("/" + b.group)
            return None if direct and b.is_main else ("cg/skip-level", "goes past the main file of the next level")
        return "cg/cross-group", f"{a.owner} calls {b.owner} beside it"
    if a.side == "main-gateway" and b.side == "gateway":
        return "cg/upward-import", "the main gateway is the last door, it does not call sub-gateways"
    if b.side == "source" and a.side != "main-gateway":
        return "cg/connection-outside-gateway", f"opens {b.owner} itself"
    return None


def check_arrows(project: GatewayProject) -> list[Finding]:
    found = {}
    for unit in project.units:
        for item in unit.imports:
            if isinstance(item, Import) and item.target and not item.type_only and item.target in project.places:
                broken = broken_rule(project.places[unit.path], project.places[item.target])
                if broken:
                    found.setdefault((unit.path, broken, item.target), Finding(
                        broken[0], unit.path, item.line, f"{broken[1]} ({item.target})"))
    return list(found.values())
