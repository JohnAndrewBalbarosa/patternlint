"""Common rule on arrows: no triangles. If A calls B and B calls C, A does not also call C."""
from machine.job import Finding, Unit
from shared.nodes.check_connections import arrows, is_hub


def triangles(graph: dict[str, dict[str, int]], config: dict) -> list[tuple[str, str, str]]:
    """(caller, middle, target) for every direct arrow that also exists as a path of two."""
    return [(caller, middle, target) for caller, targets in graph.items() for middle in targets for target in graph[middle]
            if target in targets and target not in (caller, middle)
            and not any(is_hub(path, config) for path in (caller, middle, target))]


def check_shortcuts(units: tuple[Unit, ...], config: dict) -> list[Finding]:
    graph, middles = arrows(units), {}
    for caller, middle, target in triangles(graph, config):
        middles.setdefault((caller, target), []).append(middle)
    return [Finding("common/shortcut", caller, graph[caller][target],
                    f"calls {target} directly, but {', '.join(sorted(through))} already does")
            for (caller, target), through in middles.items()]
