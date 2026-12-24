"""Reads the state machine out of Rust and TypeScript: states, transitions, loops and catch-alls. Works on blanked code."""
import re

from shared.nodes.read_flow import closing

NAME = r"(?:Outcome(?:::|\.))?[A-Z]\w*\s*(?:\([^()]*\)|\{[^{}]*\})?"            # Outcome::Sent(_)
OUTCOMES = rf"(?:{NAME}(?:\s*\|\s*{NAME})*|_)"
TO = r"(?:\{\s*|Some\(\s*|Ok\(\s*|return\s+)*(?:State(?:::|\.))?([A-Z]\w*)"
STATES = r"\(?\s*(?:State::)?[A-Z]\w*(?:\s*\|\s*(?:State::)?[A-Z]\w*)*\s*\)?"
PAIR = re.compile(rf"\(\s*({STATES})\s*,\s*({OUTCOMES})\s*\)\s*(?:if[^=]+)?=>\s*{TO}")
NESTED = re.compile(r"\b(State::\w+(?:\s*\|\s*State::\w+)*)\s*=>\s*(?:\{\s*)?match\b[^{;]*\{")
TABLE = re.compile(r"\[?\s*State\.(\w+)\s*\]?\s*:\s*\{([^{}]*)\}")
CATCH_ALL = re.compile(r"(?<![\w(,])_\s*(?:if\b[^=]*)?=>|\(\s*_\s*,[^()]*(?:\([^()]*\))?[^()]*\)\s*(?:if\b[^=]*)?=>|\bdefault\s*:")
BINDING = re.compile(r"(?<=[{,}\n])[ \t]*(?:[a-z]\w*|\(\s*[a-z]\w*\s*,[^()]*\))\s*(?:if\b[^=]*)?=>")        # other => is a _ with a name


def names(text: str) -> list[str]:
    """Sent(_) | Failed gives Sent and Failed: what an outcome carries is not a name."""
    text = re.sub(r"\([^()]*\)|\{[^{}]*\}", "", text)
    return [n for n in re.findall(r"\b(?:[A-Z]\w*|_)", text) if n not in ("State", "Outcome")]


def transitions(code: str) -> list[tuple[str, str, str]]:
    code = re.sub(r"\s+", " ", code)                                # a long blanked string makes the patterns below crawl
    found = [(a, o, m[3]) for m in PAIR.finditer(code) for a in names(m[1].strip("() \n")) for o in names(m[2])]
    for m in NESTED.finditer(code):                                 # match state { A => match outcome { X => B } }
        inside = code[m.end(): closing(code, m.end() - 1)]
        found += [(a, o, to[2]) for a in names(m[1]) for to in re.finditer(rf"({OUTCOMES})\s*=>\s*{TO}", inside) for o in names(to[1])]
    for m in TABLE.finditer(code):
        found += [(m[1], o, to) for o, to in re.findall(r"(\w+)\s*\]?\s*:\s*State\.(\w+)", m[2])]
    return found


def match_around(code: str, at: int) -> tuple[str, str]:
    """The match this place is in: its first line, and all of it."""
    around = [m for m in re.finditer(r"\b(?:match|switch)\b[^{;]*\{", code[:at]) if closing(code, m.end() - 1) > at]
    return (around[-1][0], code[around[-1].start(): closing(code, around[-1].end() - 1)]) if around else ("", "")


def catch_alls(code: str) -> list[int]:
    """Where a match over states takes everything that is left. main may do that for a setting."""
    found = [m.start() for m in CATCH_ALL.finditer(code) if re.search(r"\b(?:[Ss]tate|[Oo]utcome)\b", match_around(code, m.start())[1])]
    named = [m.end() - 1 for m in BINDING.finditer(code) if re.match(r"match\b.*\bstate\b", match_around(code, m.end())[0], re.DOTALL)]
    return found + named


def read_machine(code: str, line_of) -> dict:
    enum, states = re.search(r"\benum\s+State\s*\{", code), []
    if enum:
        inside = code[enum.end(): closing(code, enum.end() - 1)]
        flat = re.sub(r"\([^()]*\)|\{[^{}]*\}", lambda m: re.sub(r"[^\n]", " ", m[0]), inside)      # Waiting(u32)
        states = [(m[1], line_of(enum.end() + m.start(1))) for m in re.finditer(r"(?:^|,)\s*(?:#\[[^\]]*\]\s*)*([A-Z]\w*)", flat)]
    return dict(
        states=tuple(states), transitions=tuple(dict.fromkeys(transitions(code))),
        state_uses=tuple((m[1], line_of(m.start())) for m in re.finditer(r"\bState(?:::|\.)([A-Z]\w*)", code)),
        catch_alls=tuple(sorted({line_of(at) for at in catch_alls(code)})),
        state_loops=tuple(line_of(m.start()) for m in re.finditer(
            r"\bwhile\b[^{;]*\bstate\b[^{;]*\{|\bloop\s*\{\s*(?:[^{}]*=\s*)?match\s+(?:\w+\.)?state\b", code)))
