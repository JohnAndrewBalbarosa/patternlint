"""Common rules on arrows: no cycles, no many-to-many."""
import fnmatch
from itertools import combinations

from machine.job import Finding, Unit


def is_hub(path: str, config: dict) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in config["hubs"])


def arrows(units: tuple[Unit, ...]) -> dict[str, dict[str, int]]:
    """caller -> {target: line}. Type-only imports are not arrows, nothing is called through them."""
    graph = {unit.path: {} for unit in units}
    for unit in units:
        for item in unit.imports:
            if item.target in graph and item.target != unit.path and not item.type_only:
                graph[unit.path].setdefault(item.target, item.line)
    return graph


def cycles(graph: dict[str, dict[str, int]]) -> list[list[str]]:
    """Groups of files that can all reach each other (Tarjan, without recursion)."""
    index, low, stack, on_stack, groups = {}, {}, [], set(), []
    for root in graph:
        work = [(root, iter(graph[root]))] if root not in index else []
        while work:
            node, targets = work[-1]
            if node not in index:
                index[node] = low[node] = len(index)
                stack.append(node)
                on_stack.add(node)
            for target in targets:
                if target not in index:
                    work.append((target, iter(graph[target])))
                    break
                if target in on_stack:
                    low[node] = min(low[node], index[target])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    group = stack[stack.index(node):]
                    del stack[stack.index(node):]
                    on_stack -= set(group)
                    if len(group) > 1:
                        groups.append(sorted(group))
    return groups


def tangles(graph: dict[str, dict[str, int]], config: dict) -> list[list[tuple[str, str]]]:
    """Two callers sharing two targets is the smallest many-to-many. Those that share an arrow are one tangle.
    Each tangle is the list of its arrows, as (caller, target)."""
    wanted = {caller: {t for t in targets if not is_hub(t, config)} for caller, targets in graph.items()
              if not is_hub(caller, config) and "/" in caller}
    callers_of = {}
    for caller, targets in wanted.items():
        for target in targets:
            callers_of.setdefault(target, set()).add(caller)
    shared = {}
    for target, callers in callers_of.items():
        for pair in combinations(sorted(callers), 2):
            shared.setdefault(pair, set()).add(target)
    groups = []
    for pair, targets in sorted(shared.items()):
        if len(targets) > 1:
            tangle = {(caller, target) for caller in pair for target in targets}
            touching = [g for g in groups if g & tangle]
            groups = [g for g in groups if not g & tangle] + [tangle.union(*touching)]
    return sorted(sorted(group) for group in groups)


def check_connections(units: tuple[Unit, ...], config: dict) -> list[Finding]:
    graph, found = arrows(units), []
    for group in cycles(graph):
        first = group[0]
        line = next((line for target, line in graph[first].items() if target in group), 1)
        found.append(Finding("common/import-cycle", first, line, "these files import each other: " + ", ".join(group)))
    for tangle in tangles(graph, config):
        callers, targets = sorted({a for a, _ in tangle}), sorted({b for _, b in tangle})
        line = min(graph[a][b] for a, b in tangle if a == callers[0])
        found.append(Finding("common/many-to-many", callers[0], line,
                             f"{len(callers)} callers and {len(targets)} targets share {len(tangle)} arrows: "
                             f"{short(callers)} -> {short(targets)}"))
    return found


def short(paths: list[str]) -> str:
    return ", ".join(paths[:4]) + (f" and {len(paths) - 4} more" if len(paths) > 4 else "")
