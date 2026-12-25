"""Draws the state machine: every flow is a straight row, and the lines run between the rows, never through a box."""
from shared.nodes.draw_box import box, escape
from shared.nodes.split_columns import split_columns

WIDE, TALL, GAP, LANE = 172, 34, 150, 17
MANY = 4                                                    # this many arrows into one box get a color
COLORS = ("#8fd3a8", "#c3a6f0", "#e5c07b", "#7cc4e8")
FRAME = "#f2a7c3"


def find_shared_exit(states: list[str], words: dict) -> tuple[str, str, set[str]]:
    """An outcome that leads every state so far to the same box, like Failed. One arrow from a frame can say that."""
    best = ("", "", set())
    for outcome, target in sorted({(o, b) for (_, b), text in words.items() for o in text.split(", ")}):
        sources = {a for (a, b), text in words.items() if b == target and outcome in text.split(", ")}
        after, waiting = {target}, [target]
        while waiting:
            at = waiting.pop()
            new = {b for a, b in words if a == at} - after
            after |= new
            waiting += new
        if len(sources) >= max(MANY, len(best[2]) + 1) and sources == set(states) - after:
            best = (outcome, target, sources)
    return best


def pick_rows(columns: list[list[str]], edges: set[tuple[str, str]]) -> dict[str, int]:
    """What follows a box is drawn in the same row when that is free, so a flow reads as one line."""
    rows, tallest = {}, max(map(len, columns))
    for number, column in enumerate(columns):
        taken = set()
        if not number or len(columns[number - 1]) == 1 < len(column):   # it is the start, or one box fans out to all of these
            first = (tallest - len(column)) // 2
            rows |= {n: first + i for i, n in enumerate(column)}
            continue
        for name in column:
            wish = next((rows[a] for a in columns[number - 1] if (a, name) in edges and rows[a] not in taken), (tallest - 1) // 2)
            rows[name] = min((r for r in range(tallest + len(column)) if r not in taken), key=lambda r: abs(r - wish))
            taken.add(rows[name])
    return rows


def find_places(states: list[str], words: dict, target: str, inside: set[str]) -> tuple[dict, dict]:
    """The column and the row of each state. The target of the shared exit has its own row under the frame."""
    edges = {(a, b) for a, b in words if target not in (a, b)}
    columns = split_columns([n for n in states if n != target], edges)
    if target:
        columns = [part for part in ([n for n in c if n in inside] for c in columns) if part] + \
                  [part for part in ([n for n in c if n not in inside] for c in columns) if part]
    rows = pick_rows(columns, edges)
    column = {n: i for i, names in enumerate(columns) for n in names}
    if target:
        column[target] = max(column[n] for n in inside)
        rows[target] = max(rows.values()) + 1
    return column, rows


def pick_route(a: str, b: str, column: dict, rows: dict, words: dict) -> tuple[str, int]:
    """How an arrow gets there: in its own row, or through the space above a row (the number)."""
    if column[b] <= column[a]:
        return "back", rows[a]
    between = [n for n in column if column[a] < column[n] < column[b]]
    if column[b] == column[a] + 1 or all(rows[n] != rows[a] for n in between):
        return "row", rows[a]
    busy = sum(target == b for _, target in words) >= sum(source == a for source, _ in words)
    return ("out", rows[a] + 1) if busy or rows[a] == rows[b] else ("in", rows[b])


def draw_machine_map(states: list[str], words: dict[tuple[str, str], str], y: float, broken: frozenset = frozenset()) -> tuple[list[str], float, float]:
    """The shapes, the width and the height used. words: (from, to) -> the outcomes that lead there. broken: arrows to draw in red."""
    outcome, target, inside = find_shared_exit(states, words)
    left = {pair: ", ".join(o for o in text.split(", ") if (o, pair[1]) != (outcome, target)) for pair, text in words.items()}
    left = {pair: text for pair, text in left.items() if text}
    column, rows = find_places(states, left, target, inside)
    routes = {pair: pick_route(*pair, column, rows, left) for pair in left}
    for name in states:                                     # only one long arrow can have the row, the nearest one
        long = sorted((column[b], b) for (a, b), (kind, _) in routes.items() if a == name and kind == "row" and column[b] > column[a] + 1)
        routes |= {(name, b): ("out", rows[name] + 1) for _, b in long[1:]}

    lanes = {}                                              # the space above a row -> what runs there, top to bottom
    for (a, b), (kind, space) in sorted(routes.items(), key=lambda r: ("out", "in", "back").index(r[1][0]) if r[1][0] != "row" else 9):
        if kind != "row" and (kind, b) not in lanes.setdefault(space, []):
            lanes[space].append((kind, b))
    top, at = {}, y + (24 if target else 0)
    for row in range(max(rows.values()) + 2):
        space = 14 + LANE * len(lanes.get(row, [])) + (34 if target and row == rows[target] else 0)
        top[row], at = at + space, at + space + TALL
    lane = {(space, key): top[space] - 9 - LANE * (len(keys) - 1 - i) - (0 if not target or space != rows[target] else 34)
            for space, keys in lanes.items() for i, key in enumerate(keys)}
    last = max((column[n] for n in inside), default=99)
    place = {n: (34 + column[n] * (WIDE + GAP) + (40 if column[n] > last else 0), top[rows[n]]) for n in states}

    many = [b for b in states if sum(end == b and column[a] < column[b] for a, end in left) >= MANY]
    color = {b: COLORS[i % len(COLORS)] for i, b in enumerate(many)}
    ends = {}                                               # boxes in one column get their own last turn
    for b in states:
        ends[b] = 14 + 7 * sum(column[n] == column[b] and rows[n] < rows[b] for n in states)
    lines, texts = [], []
    for (a, b), text in sorted(left.items()):
        (ax, ay), (bx, by), (kind, space) = place[a], place[b], routes[a, b]
        start, end, middle, goal = ax + WIDE, bx - 1, ay + TALL / 2, by + TALL / 2
        turn, level = start + 14, lane.get((space, (kind, b)), 0)
        inlet = max(bx - ends[b], turn)
        style = f' style="stroke:{color[b]}"' if b in color else ""
        if kind == "back":
            x1, x2 = ax + WIDE * .75, bx + WIDE * .3
            road = f"M{x1:.0f} {ay:.0f}V{level:.0f}H{x2:.0f}V{by - 1:.0f}" if rows[a] == rows[b] else \
                   f"M{x1:.0f} {ay:.0f}V{level:.0f}H{bx + WIDE + 7:.0f}V{goal + 9:.0f}H{bx + WIDE + 1:.0f}"
            style, word = ' stroke-dasharray="5 4"', (x1 - 8 - 6.2 * len(text), level - 4)
        elif kind == "row" and column[b] == column[a] + 1 and b not in color:
            road, word = f"M{start:.0f} {middle:.0f}H{turn:.0f}V{goal:.0f}H{end:.0f}", (turn + 8, goal - 5)
        elif kind == "row":
            road, word = f"M{start:.0f} {middle:.0f}H{inlet:.0f}V{goal:.0f}H{end:.0f}", (turn + 8, middle - 5)
        elif kind == "out":
            road, word = f"M{start:.0f} {middle + 9:.0f}H{start + 7:.0f}V{level:.0f}H{inlet:.0f}V{goal:.0f}H{end:.0f}", (start + 14, level - 4)
        else:
            road, word = f"M{start:.0f} {middle:.0f}H{turn:.0f}V{level:.0f}H{inlet:.0f}V{goal:.0f}H{end:.0f}", (turn + 8, level - 4)
        if (a, b) in broken:
            style = ' style="stroke:#ff6b6b;stroke-width:2.4;marker-end:url(#r)"'
        lines.append(f'<path class="e"{style} d="{road}"><title>{escape(f"{a} -> {b} {text}")}</title></path>')
        tint = f' style="fill:{color[b]}"' if b in color and kind != "back" else ""
        if kind == "row" and column[b] == column[a] + 1 and len(text) * 6.2 > GAP - 46:
            tint += f' textLength="{GAP - 46}" lengthAdjust="spacingAndGlyphs"'
        texts.append(f'<text class="s w"{tint} x="{word[0]:.0f}" y="{word[1]:.0f}">{escape(text)}</text>')
    frame = []
    if target:
        (tx, ty), low = place[target], place[target][1] - 26
        right = max(place[n][0] for n in inside) + WIDE + 22
        frame = [f'<rect x="12" y="{y:.0f}" width="{right - 12:.0f}" height="{low - y:.0f}" rx="14" fill="{FRAME}" fill-opacity=".04" '
                 f'stroke="{FRAME}" stroke-opacity=".6"/>',
                 f'<text class="s w" style="fill:{FRAME}" x="24" y="{y + 17:.0f}">{escape(outcome)} in any of these {len(inside)} -&gt; {escape(target)}</text>',
                 f'<path class="e" style="stroke:{FRAME};stroke-width:2.4" d="M{tx + WIDE / 2:.0f} {low:.0f}V{ty - 1:.0f}">'
                 f"<title>{escape(f'{outcome} -> {target} from: ' + ', '.join(sorted(inside)))}</title></path>",
                 f'<text class="s w" style="fill:{FRAME}" x="{tx + WIDE / 2 + 9:.0f}" y="{low + 16:.0f}">{escape(outcome)}</text>']
    shapes = [box(*place[n], WIDE, n, "state", tip=n) for n in states]
    return [*frame, *lines, *texts, *shapes], max(x for x, _ in place.values()) + WIDE + 30, max(h for _, h in place.values()) + TALL + 10 - y
