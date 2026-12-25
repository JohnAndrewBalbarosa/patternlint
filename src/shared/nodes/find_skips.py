"""Triangles between states: A goes to B, B goes to C, and A also goes straight to C, into the middle of the flow."""
import re

MANY = 4                    # a state is a shared exit from this many ways in, when those are also more than half of the states


def reach(start: set[str], arrows: set[tuple[str, str]]) -> set[str]:
    seen, waiting = set(start), list(start)
    while waiting:
        at = waiting.pop()
        for a, b in arrows:
            if a == at and b not in seen:
                seen.add(b)
                waiting.append(b)
    return seen


def first_state(mains: list, states: dict) -> str:
    """The state main starts in, or else the first one in the list."""
    starts = [m[1] for main in mains for m in re.finditer(r"\bstate\b[^=\n]*=[^=\n>]*?\bState(?:::|\.)(\w+)", main.text)]
    return next((name for name in [*starts, *states] if name in states), "")


def find_skips(arrows: set[tuple[str, str]], starts: set[str], ends: set[str]) -> list[tuple[str, list[str], str]]:
    """(from, the states in between, to). Three kinds of arrows are fine, because they do not enter a flow half way:
    to the end or a state that only leads to the end, to an exit most states share (like Failing), and back to an earlier state."""
    arrows = {(a, b) for a, b in arrows if a != b}
    states = {state for arrow in arrows for state in arrow} | starts
    ends = ends | {state for state in states if all(a != state for a, _ in arrows)}
    closing = ends | {state for state in states if {b for a, b in arrows if a == state} <= ends}
    ways_in = {state: {a for a, b in arrows if b == state} for state in states}
    shared = {state for state in states
              if len(ways_in[state]) >= MANY and 2 * len(ways_in[state]) > len(states - ends - {state})}
    before = {state: reach(starts - {state}, {(a, b) for a, b in arrows if state not in (a, b)}) for state in states}
    ahead = {(a, b) for a, b in arrows if a in before[b]}           # the others go back: b always comes before a
    found = []
    for a, c in sorted(ahead):
        between = sorted(b for b in states - shared if (a, b) in ahead and (b, c) in ahead)
        if between and c not in closing | shared:
            found.append((a, between, c))
    return found
