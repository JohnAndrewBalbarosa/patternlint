"""The rules on a drawing itself, before or without code: states, steps of a pipeline, or files."""
from machine.job import Drawing, Finding
from shared.nodes.check_connections import cycles, is_hub, short, tangles
from shared.nodes.check_shortcuts import triangles
from shared.nodes.find_skips import find_skips, reach


def check_drawings(drawings: tuple[Drawing, ...], config: dict) -> list[Finding]:
    found = []
    for drawing in drawings:
        name = f"{drawing.name}: " if drawing.name else ""
        problems = {"states": check_states, "pipeline": check_loops, "boxes": check_boxes, "unknown": check_nothing}[drawing.kind](drawing, config)
        problems += [("not-checked", line, "this arrow could not be read") for line in drawing.unread]
        found += [Finding(f"uml/{rule}", drawing.path, line, name + message) for rule, line, message in problems]
    return found


def check_nothing(drawing: Drawing, config: dict) -> list[tuple[str, int, str]]:
    return [("not-checked", drawing.line, "no state, component or flow diagram found here")]


def line_of(drawing: Drawing, a: str, b: str) -> int:
    return next((line for start, end, line in drawing.arrows if (start, end) == (a, b)), drawing.line)


def check_states(drawing: Drawing, config: dict) -> list[tuple[str, int, str]]:
    arrows = {(a, b) for a, b, _ in drawing.arrows} | {(a, "[*]") for a in drawing.ends}
    first = {box for box in drawing.boxes if all(b != box for a, b in arrows if a != b)}
    starts = set(drawing.starts) or first or set(drawing.boxes[:1])
    ends = {"[*]"} | set(config["dfa-dag"]["terminal"]) | {box for box in drawing.boxes if all(a != box for a, _ in arrows)}
    reached, ending = reach(starts, arrows), reach(ends, {(b, a) for a, b in arrows})
    found = [("unreachable", drawing.line, f"no arrow leads to {box}") for box in drawing.boxes if box not in reached]
    found += [("dead-end", drawing.line, f"{box} can never reach the end") for box in drawing.boxes if box not in ending]
    return found + [("triangle", line_of(drawing, a, c), f"{a} goes straight to {c}, but {', '.join(between)} already leads there")
                    for a, between, c in find_skips(arrows, starts, ends)]


def graph_of(drawing: Drawing) -> dict[str, dict[str, int]]:
    graph = {box: {} for box in drawing.boxes}
    for a, b, line in drawing.arrows:
        graph[a].setdefault(b, line)
    return graph


def check_loops(drawing: Drawing, config: dict) -> list[tuple[str, int, str]]:
    graph = graph_of(drawing)
    return [("cycle", min(graph[a][b] for a in group for b in graph[a] if b in group), "these lead back to each other: " + ", ".join(group))
            for group in cycles(graph)] + [("cycle", graph[a][a], f"{a} leads to itself") for a in graph if a in graph[a]]


def place_of(box: str, config: dict) -> str:
    """The box as a path, so the settings for shared folders count here too. A file outside folders, like main.py, may use many."""
    if is_hub(f"{box}/", config):
        return f"{box}/"
    return box if "/" in box or "." in box else f"drawn/{box}"


def check_boxes(drawing: Drawing, config: dict) -> list[tuple[str, int, str]]:
    places = {box: place_of(box, config) for box in drawing.boxes}
    names = {place: box for box, place in places.items()}
    graph = {places[a]: {places[b]: line for b, line in to.items()} for a, to in graph_of(drawing).items()}
    middles, found = {}, check_loops(drawing, config)
    for a, middle, c in triangles(graph, config):
        middles.setdefault((a, c), []).append(names[middle])
    found += [("triangle", graph[a][c], f"{names[a]} goes straight to {names[c]}, but {', '.join(sorted(through))} already leads there")
              for (a, c), through in middles.items()]
    return found + [("many-to-many", min(graph[a][b] for a, b in tangle),
                     f"{short(sorted({names[a] for a, _ in tangle}))} -> {short(sorted({names[b] for _, b in tangle}))}")
                    for tangle in tangles(graph, config)]
