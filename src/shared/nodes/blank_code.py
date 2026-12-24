"""Blanks out comments and strings of a Rust or TypeScript file. Same length and same lines, so positions stay true.

Names that a string takes from the code stay readable: Rust "{name}" and TypeScript `${name(x)}`.
"""
import re

TOKENS = {
    "rust": re.compile(r"""
        (?P<line>//[^\n]*) | (?P<block>/\*) | (?P<brace>[{}])
        | (?P<string>\b[bc]?r(?P<hash>\#*)"[\s\S]*?"(?P=hash) | (?:\b[bc])?"(?:\\[\s\S]|[^"\\])*")
        | (?P<char>(?:\bb)?'(?:\\.[^'\n]*|[^\\'\n])')""", re.VERBOSE),
    "typescript": re.compile(r"""
        (?P<line>//[^\n]*) | (?P<block>/\*) | (?P<brace>[{}]) | (?P<template>`)
        | (?P<string>"(?:\\[\s\S]|[^"\\\n])*"|'(?:\\[\s\S]|[^'\\\n])*')
        | (?P<regex>/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-z]*)""", re.VERBOSE),
}
CAPTURE = re.compile(r"(?<!\{)\{([a-z_]\w*)(?::[^{}]*)?\}(?!\})")        # println!("{name}")
BEFORE_REGEX = re.compile(r"(?:^|[(,=:\[!&|?{};+>]|\breturn)\s*$")       # elsewhere a / divides


def spaces(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def end_of_block(text: str, at: int, nested: bool) -> int:
    """Index after the comment that opens at `at`. Rust comments can hold comments."""
    depth = 0
    for mark in re.finditer(r"/\*|\*/", text[at:]):
        depth = depth + 1 if mark[0] == "/*" and (nested or not depth) else depth - (mark[0] == "*/")
        if depth == 0:
            return at + mark.end()
    return len(text)


def hollow(piece: str, lang: str) -> str:
    """A string with its quotes and nothing inside, except the names it takes from the code."""
    inside = spaces(piece)
    for name in CAPTURE.finditer(piece) if lang == "rust" else ():
        inside = inside[: name.start(1)] + name[1] + inside[name.end(1):]
    return '"' + inside[1:-1] + '"'


def template(text: str, at: int) -> tuple[str, int]:
    """From one backtick to the other. What is inside ${ } is code, so it is kept, in round brackets."""
    out, i = ['"'], at + 1
    while i < len(text) and text[i] != "`":
        if text.startswith("${", i):
            inside, end = scan(text, i + 2, "typescript", inside=True)
            out.append(f" ({inside})")
            i = end + 1
        else:
            step = 2 if text[i] == "\\" else 1
            out.append(spaces(text[i: i + step]))
            i += step
    return "".join([*out, '"']), i + 1


def scan(text: str, at: int, lang: str, inside: bool = False) -> tuple[str, int]:
    """Blanks to the end of the text, or to the } that closes a ${ } part. Returns the text and where it stopped."""
    out, depth = [], 0
    while token := TOKENS[lang].search(text, at):
        kind, end = token.lastgroup, token.end()
        out.append(text[at: token.start()])
        if kind == "brace":
            depth += 1 if token[0] == "{" else -1
            if inside and depth < 0:
                return "".join(out), token.start()
            out.append(token[0])
        elif kind == "template":
            piece, end = template(text, token.start())
            out.append(piece)
        elif kind == "block":
            end = end_of_block(text, token.start(), nested=lang == "rust")
            out.append(spaces(text[token.start(): end]))
        elif kind == "regex" and not BEFORE_REGEX.search(text[max(token.start() - 40, 0): token.start()]):
            end = token.start() + 1
            out.append("/")
        else:
            out.append(spaces(token[0]) if kind == "line" else hollow(token[0], lang))
        at = end
    return "".join([*out, text[at:]]), len(text)


def without_tests(code: str) -> str:
    """Rust keeps unit tests in the same file, behind #[cfg(test)]. They are not part of the design."""
    for mark in re.finditer(r"#\[cfg\((?:test|all\([^\]]*\btest\b[^\]]*\))\)\]", code):
        opens = re.compile(r"[{;]").search(code, mark.end())
        end = opens.start() + 1 if opens else len(code)
        depth = 1
        while opens and opens[0] == "{" and depth and end < len(code):
            depth += (code[end] == "{") - (code[end] == "}")
            end += 1
        code = code[: mark.start()] + spaces(code[mark.start(): end]) + code[end:]
    return code


def blank_code(text: str, lang: str) -> str:
    code, _ = scan(text, 0, lang)
    return without_tests(code) if lang == "rust" else code
