"""Cuts Rust and TypeScript functions into straight-line statements, for the flow reader. Works on blanked code."""
import re

from shared.nodes.read_flow import closing, split_args

FUNCTION = {
    "rust": re.compile(r"\bfn\s+(\w+)"),
    "typescript": re.compile(r"\bfunction\s*\*?\s*(\w+)|\b(?:const|let)\s+(\w+)\s*(?::(?:[^=;]|=>)+)?=\s*(?:async\b\s*)?(?=[(<])"),
}
GENERICS = re.compile(r"(?:::\s*)?<[\w\s,:.&'|\[\]<>]*>(?=\s*\()")           # load::<Status>(x) is load(x)
FIELD = re.compile(r"([{,]\s*)\w+(\s*:(?!:))")                                # Route { kind: x } uses x, not kind
NEW_LINE = {"rust": re.compile(r"\s*\n\s*(?=let\b)"),                         # after a block that has no ;
            "typescript": re.compile(r"(?<=[\w)\]}\"])[ \t]*\n\s*(?=(?!(?:as|in|of|instanceof|else|satisfies|catch|finally)\b)[\w{])")}


def after_generics(code: str, at: int) -> int:
    """Index of the first character after blanks and <...>."""
    while at < len(code) and code[at].isspace():
        at += 1
    depth = 0
    for i in range(at, len(code) if code[at: at + 1] == "<" else at):
        depth += code[i] == "<"
        depth -= code[i] == ">" and code[i - 1] not in "-="
        if depth == 0:
            return after_generics(code, i + 1)
    return at


def body_of(code: str, at: int, is_arrow: bool) -> str | None:
    """The body that starts after the parameters: a block, or the expression of an arrow function."""
    if is_arrow and not re.match(r"\s*(?:=>|:)", code[at: at + 80]):
        return None                                             # const x = (a + b) is not a function
    ready = not is_arrow
    while at < len(code) and code[at] != ";":
        if code.startswith("=>", at) and is_arrow:
            ready, at = True, after_generics(code, at + 2)
            if code[at: at + 1] != "{":
                return first_statement(code[at:])
        if code[at] == "{":
            end = closing(code, at)
            if ready and not code[end + 1:].lstrip()[:1] == "{":
                return code[at + 1: end]
            at = end                                            # the return type is an object: ): { a: string } {
        elif code[at] in "([":
            at = closing(code, at)
        elif code[at] == "<":
            at = max(after_generics(code, at) - 1, at)
        at += 1
    return None


def first_statement(code: str) -> str:
    depth = 0
    for i, char in enumerate(code):
        depth += (char in "([{") - (char in ")]}")
        if depth < 0 or depth == 0 and (char == ";" or NEW_LINE["typescript"].match(code, i)):
            return code[:i]
    return code


def top_level(text: str, wanted: str) -> int:
    """Index of the first = or : that is not inside brackets or part of a longer sign, or -1."""
    depth = 0
    for i, char in enumerate(text):
        around = text[max(i - 1, 0): i] + text[i + 1: i + 2]
        depth += (char in "([{<") - (char in ")]}" or char == ">" and text[i - 1: i] not in ("-", "="))
        if char == wanted and depth == 0 and not set(around) & set("=!>" if wanted == "=" else ":"):
            return i
    return -1


def binding(piece: str) -> tuple[list[str], str]:
    """let (a, b): T = right side; gives ([a, b], right side)."""
    again = re.match(r"\s*([a-z_]\w*)\s*=(?![=>])", piece)
    if again:
        return [again[1]], piece[again.end():]
    declares = re.match(r"\s*(?:export\s+)?(?:let|const|var)\s+", piece)
    at = top_level(piece[declares.end():], "=") if declares else -1
    if at < 0:
        return [], re.sub(r"^\s*return\b", "", piece)
    left = piece[declares.end(): declares.end() + at]
    kind = top_level(left, ":")
    names = re.findall(r"(?<![\w:.])(?!(?:mut|ref)\b)[a-z_]\w*(?!\w|\s*::)", left if kind < 0 else left[:kind])
    return names, piece[declares.end() + at + 1:]


def statements(body: str, line: int, lang: str) -> list:
    """Top-level statements of a function body as (names, right side, line)."""
    cuts, depth = [0], 0
    for i, char in enumerate(body):
        depth += (char in "([{") - (char in ")]}")
        if depth == 0 and (char == ";" or char in " \t\n" and NEW_LINE[lang].match(body, i)):
            cuts.append(i + 1)
    found = []
    for start, end in zip(cuts, [*cuts[1:], len(body) + 1]):
        piece = body[start: end].rstrip("; \t\n")
        if piece.strip():
            at = line + body.count("\n", 0, start + len(piece) - len(piece.lstrip()))
            names, right = binding(piece)
            found.append((names, FIELD.sub(r"\1_\2", GENERICS.sub("", right)), at))
    return found


def read_functions(code: str, lang: str) -> dict[str, tuple[list[str], list, int]]:
    """name -> (parameters, statements, line)."""
    found = {}
    for match in FUNCTION[lang].finditer(code):
        opens = after_generics(code, match.end())
        if code[opens: opens + 1] != "(":
            continue
        end = closing(code, opens)
        is_arrow = lang == "typescript" and not match[1]
        body = body_of(code, end + 1, is_arrow)
        if body is None:
            continue
        params = [re.split(r":(?!:)", p)[0].strip() for p in split_args(code[opens + 1: end], generics=True)]
        start = code.index(body, end)
        name = next(filter(None, match.groups()))
        found[name] = (params, statements(body, code.count("\n", 0, start) + 1, lang), code.count("\n", 0, match.start()) + 1)
    return found
