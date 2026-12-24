"""Draws the project as one SVG picture, straight from the code: the workflow on top, the file map below."""
from html import escape as html_escape

from machine.job import Finding, Unit
from shared.nodes.check_connections import arrows, is_hub
from shared.nodes.dag_project import dag_project, snake
from shared.nodes.draw_flow import layers, real_calls
from shared.nodes.gateway_project import gateway_project

STYLE = ("svg{background:#101418}text{font:13px system-ui,sans-serif;fill:#e9eef1;text-anchor:middle}"
         ".h{font-size:18px;font-weight:700;fill:#58c4dd;text-anchor:start}.s{font-size:11px;fill:#a3b1bb}"
         ".b{fill:#1d2932;stroke:#536573;stroke-width:1.4}.post,.gateway{stroke:#ff9f68}.pre{stroke:#83c167}"
         ".state{stroke:#f4d35e}.f{fill:#182027;stroke:#33414c}.bad .b,.b.bad{stroke:#ff6b6b;stroke-width:2.4}"
         ".e{fill:none;stroke:#8296a3;stroke-width:1.4;marker-end:url(#a)}"
         ".r{fill:none;stroke:#ff6b6b;stroke-width:2.2;marker-end:url(#r)}.s.n,.n{text-anchor:start}.x{stroke-dasharray:3 5;opacity:.75}")
MARKERS = "".join(f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" '
                  f'orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
                  for i, c in (("a", "#8296a3"), ("r", "#ff6b6b")))
MANY = 14           # files shown per folder
MANY_RED = 60       # more red arrows than this cannot be read, so they become a count


def escape(text: str) -> str:
    """Safe inside XML, where control characters are not allowed at all."""
    return html_escape("".join(c if c.isprintable() or c == "\n" else "?" for c in text))


def short(path: str) -> str:
    return path.rsplit("/", 1)[-1].rsplit(".", 1)[0]


def box(x: float, y: float, w: float, label: str, kind: str = "", h: float = 34, tip: str = "") -> str:
    title = f"<title>{escape(tip)}</title>" if tip else ""
    size = f' textLength="{w - 12:.0f}" lengthAdjust="spacingAndGlyphs"' if len(label) * 7.4 > w - 8 else ""
    return (f'<g>{title}<rect class="b {kind}" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="7"/>'
            f'<text x="{x + w / 2:.0f}" y="{y + h / 2 + 4.5:.0f}"{size}>{escape(label)}</text></g>')


def curve(a: tuple[float, float], b: tuple[float, float], kind: str = "e", tip: str = "") -> str:
    middle = (a[0] + b[0]) / 2
    return (f'<path class="{kind}" d="M{a[0]:.0f} {a[1]:.0f}C{middle:.0f} {a[1]:.0f} {middle:.0f} {b[1]:.0f} {b[0]:.0f} {b[1]:.0f}">'
            f"<title>{escape(tip)}</title></path>")


def columns(nodes: list[str], edges: set[tuple[str, str]]) -> list[list[str]]:
    """Left to right by the longest path. Arrows that go back are left out of the count, so a cycle cannot hang it."""
    order, seen, forward = [], {}, []

    for root in nodes:
        work = [(root, iter(sorted(b for a, b in edges if a == root)))] if root not in seen else []
        seen.setdefault(root, "open")
        while work:
            node, following = work[-1]
            step = next(following, None)
            if step is None:
                seen[node] = "done"
                order.append(node)
                work.pop()
            elif seen.get(step) != "open":
                forward.append((node, step))
                if step not in seen:
                    seen[step] = "open"
                    work.append((step, iter(sorted(b for a, b in edges if a == step))))
    level = dict.fromkeys(nodes, 0)
    for node in reversed(order):
        for a, b in forward:
            if a == node:
                level[b] = max(level[b], level[a] + 1)
    return [[n for n in nodes if level[n] == depth] for depth in sorted(set(level.values()))]


def draw_layers(rows: list[list[str]], edges, labels: dict, kinds: dict, y: float, words: dict) -> tuple[list[str], float, float]:
    """Nodes in columns with arrows between them. Returns the shapes, the width and the height used."""
    wide, gap, tall = 172, 64 if not words else 132, max(len(row) for row in rows) * 48
    place = {n: (20 + i * (wide + gap), y + (tall - len(row) * 48) / 2 + j * 48) for i, row in enumerate(rows) for j, n in enumerate(row)}
    column = {n: i for i, row in enumerate(rows) for n in row}
    lines, texts, lanes, dashes = [], [], 0, ' stroke-dasharray="5 4"'
    for a, b in sorted(edges, key=lambda e: (abs(column[e[1]] - column[e[0]]), column[e[0]], e)):
        (ax, ay), (bx, by), word = place[a], place[b], words.get((a, b), "")
        tip = f"{labels[a]} -> {labels[b]} {word}"
        if column[b] == column[a] + 1:
            lines.append(curve((ax + wide, ay + 17), (bx - 1, by + 17), tip=tip))
            texts += [f'<text class="s" x="{(ax + wide + bx) / 2:.0f}" y="{(ay + by) / 2 + 12:.0f}">{escape(word)}</text>'] if word else []
            continue
        lanes += 1                                  # skips a column or goes back: its own lane under the boxes
        low, back = y + tall + lanes * 18, column[b] <= column[a]
        x1, x2 = ax + wide + 5 + lanes * 4 % 24, (bx + wide + 9 + lanes * 4 % 24 if back else bx - 14 - lanes * 4 % 24)
        lines.append(f'<path class="e"{dashes if back else ""} d="M{ax + wide:.0f} {ay + 24:.0f}H{x1:.0f}V{low:.0f}'
                     f'H{x2:.0f}V{by + (10 if back else 24):.0f}H{bx + wide + 1 if back else bx - 1:.0f}"><title>{escape(tip)}</title></path>')
        texts += [f'<text class="s" x="{(x1 + x2) / 2:.0f}" y="{low - 4:.0f}">{escape(word)}</text>'] if word else []
    shapes = [box(*place[n], wide, labels[n], kinds.get(n, ""), tip=n) for n in place]
    return [*lines, *shapes, *texts], 40 + len(rows) * (wide + gap), tall + lanes * 18 + 10


def draw_machine(units, config, y: float) -> tuple[list[str], float, float]:
    project = dag_project(units, config)
    gate = next((u for u in units if u.path.startswith("machine/") and u.stem == "gate"), None)
    words = {}
    for a, outcome, b in gate.transitions if gate else ():
        if a in project.states and b in project.states:
            words[a, b] = f"{words[a, b]}, {outcome}" if (a, b) in words else outcome
    states = list(project.states)
    out, width, top = [], 0, y
    if states:
        out.append(f'<text class="h" x="20" y="{y:.0f}">The machine: loops only here</text>')
        shapes, width, height = draw_layers(columns(states, set(words)), set(words), {s: s for s in states},
                                            dict.fromkeys(states, "state"), y + 20, words)
        out, y = out + shapes, y + height + 60
    for name, files in project.pipelines.items():
        flow = files["flow"].flow if "flow" in files else None
        if flow and flow.nodes:
            kinds = {n: project.roles.get(n, "") for n in flow.nodes}
            out.append(f'<text class="h" x="20" y="{y:.0f}">{escape(next((s for s in states if snake(s) == name), name))}</text>')
            shapes, used, height = draw_layers(layers(flow), flow.edges, {n: short(n) for n in flow.nodes}, kinds, y + 14, {})
            out, width, y = out + shapes, max(width, used), y + height + 46
    return out, width, y - top


def draw_tree(owners: list[str], top: str, door: tuple[float, float], x: float, y: float, side: int, kind) -> list[str]:
    """The groups of one main in a column beside it. side -1: left of the main, 1: right. Deeper groups step away from it."""
    place = {o: (x + side * max(o.count("/") - 1, 0) * 26, y + i * 46) for i, o in enumerate(owners)}
    near = 0 if side > 0 else 210                               # the edge of a box that looks at the main
    lines, boxes = [], []
    for owner, (left, row) in place.items():
        above = owner.rsplit("/", 1)[0]
        if above in place:
            px, py = place[above]
            lines.append(f'<path class="{kind(above, owner)}" d="M{px + near + side * 12:.0f} {py + 34:.0f}V{row + 17:.0f}H{left + near - side:.0f}">'
                         f"<title>{escape(above)} -> {escape(owner)}</title></path>")
        else:
            lines.append(curve(door, (left + near - side, row + 17), kind(top, owner), f"{top} -> {owner}"))
        boxes.append(box(left, row, 210, owner.split("/", 1)[-1], "gateway" if side > 0 else "", tip=owner))
    return lines + boxes


def draw_cascade(units, config, y: float) -> tuple[list[str], float, float]:
    project = gateway_project(units, config)
    calls = real_calls(units, project)
    kind = lambda a, b: "e" if (a, b) in calls else "e x"          # dashed: the folders promise it, the code does not call it
    top_in, top_out = project.settings["main_controller"], project.settings["main_gateway"]
    owners = {side: sorted({p.owner for p in project.places.values() if p.side == side}) for side in ("controller", "gateway")}
    if not owners["controller"] and not owners["gateway"]:
        return [f'<text class="h" x="20" y="{y:.0f}">No controllers or gateways yet</text>'], 0, 20
    tall = max(len(owners["controller"]), len(owners["gateway"])) * 46
    start, middle = y + 20, y + 20 + tall / 2 - 23
    rows = lambda side: start + (tall - len(owners[side]) * 46) / 2
    deep = {side: max([o.count("/") - 1 for o in names if "/" in o] or [0]) * 26 for side, names in owners.items()}
    left = 20 + deep["controller"]
    first, second = left + 210 + 90, left + 210 + 90 + 170 + 110
    out = [f'<text class="h" x="20" y="{y:.0f}">Only the two mains are connected</text>'
           f'<text class="s n" x="400" y="{y:.0f}">Solid: this call is in the code. Dashed: only the folder names say so, no call was found.</text>']
    out += draw_tree(owners["controller"], top_in, (first, middle + 17), left, rows("controller"), -1, kind)
    out += draw_tree(owners["gateway"], top_out, (second + 170, middle + 17), second + 260, rows("gateway"), 1, kind)
    out += [curve((first + 170, middle + 17), (second - 1, middle + 17), kind(top_in, top_out), f"{top_in} -> {top_out}"),
            box(first, middle, 170, top_in, "state"), box(second, middle, 170, top_out, "gateway")]
    return out, max(second + 260 + 210 + deep["gateway"] + 20, 900), tall + 50


def draw_files(units, config: dict, findings: tuple[Finding, ...], y: float) -> tuple[list[str], float, float]:
    """Big box = folder, small box = file. Grey arrows join folders, red ones are the arrows that broke a rule."""
    graph = arrows(units)
    broken = {}
    for finding in findings:
        if finding.severity != "hint":
            broken.setdefault(finding.path, []).append(finding)
    folder = lambda path: path.rsplit("/", 1)[0] if "/" in path else "."
    inside = {}
    for unit in units:
        inside.setdefault(folder(unit.path), []).append(unit.path)
    edges = {(folder(a), folder(b)) for a, targets in graph.items() for b in targets
             if folder(a) != folder(b) and not is_hub(b, config)}
    place, shapes, x, tallest = {}, [], 20, 0
    for row in columns(sorted(inside), edges):
        at = y + 24
        for name in row:
            files = sorted(inside[name], key=lambda p: (p not in broken, p))
            shown = files[:MANY]
            height = 34 + 28 * len(shown) + (18 if len(files) > MANY else 4)
            count = sum(len(broken.get(p, [])) for p in inside[name])
            label = (name if name != "." else "top level") + "/" + (f"  {count} problems" if count > 1 else "  1 problem" if count else "")
            fit = ' textLength="210" lengthAdjust="spacingAndGlyphs"' if len(label) * 7.4 > 210 else ""
            shapes.append(f'<rect class="b f" x="{x}" y="{at}" width="230" height="{height}" rx="10"/>'
                          f'<text class="n" x="{x + 10}" y="{at + 20}"{fit}>{escape(label)}</text>')
            place[name] = (x, at + 16)
            for i, path in enumerate(shown):
                place[path] = (x + 8, at + 30 + 28 * i + 12)
                tip = path + "".join(f"\n{f.rule}: {f.message}" for f in broken.get(path, []))
                shapes.append(box(x + 8, at + 30 + 28 * i, 214, path.rsplit("/", 1)[-1], "bad" if path in broken else "", 24, tip))
            if len(files) > MANY:
                shapes.append(f'<text class="s" x="{x + 115}" y="{at + height - 6}">and {len(files) - MANY} more files</text>')
            at += height + 22
        x, tallest = x + 330, max(tallest, at - y)
    grey, red = [], []
    for a, b in sorted(edges):
        (ax, ay), (bx, by) = place[a], place[b]
        grey.append(curve((ax + 230, ay), (bx - 1, by), tip=f"{a} -> {b}") if bx > ax else curve((ax, ay), (bx + 231, by), tip=f"{a} -> {b}"))
    for path, items in sorted(broken.items()):
        for finding in items:
            target = next((t for t, line in graph.get(path, {}).items() if line == finding.line and t in finding.message), None)
            if target in place and path in place:
                (ax, ay), (bx, by) = place[path], place[target]
                start, end = ((ax + 214, ay), (bx - 1, by)) if bx > ax else ((ax, ay), (bx + 215, by)) if bx < ax else ((ax + 214, ay), (bx + 215, by))
                if bx == ax:
                    red.append(f'<path class="r" d="M{start[0]} {start[1]}C{ax + 262} {ay} {ax + 262} {by} {end[0]} {end[1]}"><title>{escape(finding.message)}</title></path>')
                else:
                    red.append(curve(start, end, "r", f"{finding.rule}: {finding.message}"))
    note = "Red breaks a rule, point at it to see why. Arrows into folders made to be shared are left out."
    if len(red) > MANY_RED:
        note, red = f"{len(red)} arrows break a rule, too many to draw. Each folder shows its count.", []
    title = f'<text class="h" x="20" y="{y:.0f}">Files</text><text class="s n" x="75" y="{y:.0f}">{note}</text>'
    return [title, *grey, *red, *shapes], x, tallest + 20


def draw_graph(units: tuple[Unit, ...], config: dict, findings: tuple[Finding, ...]) -> str:
    workflow = draw_machine if config["pattern"] == "dfa-dag" else draw_cascade
    top, wide_top, height = workflow(units, config, 40)
    files, wide, more = draw_files(units, config, findings, 40 + height + 20)
    width, total = max(wide_top, wide, 700), 40 + height + 20 + more
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {total:.0f}" width="{width:.0f}" height="{total:.0f}">'
            f"<style>{STYLE}</style><defs>{MARKERS}</defs>\n" + "\n".join([*top, *files]) + "\n</svg>\n")
