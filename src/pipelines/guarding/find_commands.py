"""Finds the git and gh commands in a shell line, and the folder each one works in."""
import os
import re
import shlex

SIGNS = ";&|()\n"
WITH_VALUE = {"git": {"-C", "-c", "--git-dir", "--work-tree"}, "gh": {"-R", "--repo"}}
BEFORE = {"sudo", "env", "command", "time", "nohup", "exec", "if", "then", "else", "elif", "do", "while", "until", "!", "{"}
SHELLS = {"bash", "sh", "zsh"}
HERE_DOCUMENT = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2[ \t]*(?=\n|$)", re.DOTALL)


def words(line: str) -> list[str]:
    """The words of a shell line, with its signs (; && | and new lines) as words of their own."""
    line = HERE_DOCUMENT.sub(r" \3", line.replace("\\\n", " "))         # a here-document is text, not commands
    lexer = shlex.shlex(line, posix=True, punctuation_chars=SIGNS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        return list(lexer)
    except ValueError:                      # an open quote: fall back to plain splitting
        return re.findall(r"[;&|()\n]+|[^\s;&|()]+", line)


def place_of(folder: str, value: str) -> str:
    return os.path.join(folder, os.path.expanduser(os.path.expandvars(value)))


def read_call(part: list[str], folder: str) -> tuple[list[str], str]:
    """git -C x commit gives ([git, commit], x): the words without the options, and the folder it works in."""
    name, place, rest, at = os.path.basename(part[0]), folder, [], 1
    while at < len(part):
        if part[at] in WITH_VALUE[name]:
            place = place_of(place, part[at + 1]) if part[at] == "-C" and at + 1 < len(part) else place
            at += 2
            continue
        if name == "gh" and (source := re.fullmatch(r"(?:--source|-s)(?:=(.+))?", part[at])):
            place = place_of(folder, source[1] or (part[at + 1] if at + 1 < len(part) else "."))
        rest += [part[at]] if not part[at].startswith("-") else []
        at += 1
    return [name, *rest], place


def find_commands(request: dict[str, str], gated: list[str]) -> list[tuple[str, str]]:
    """[(command, folder)], for example ("git commit", "/home/me/project")."""
    found, folder, part, outside, is_comment = [], request["folder"], [], [], False
    for word in [*words(request["command"]), "\n"]:
        if not set(word) <= set(SIGNS):
            is_comment = is_comment or word.startswith("#")
            part += [] if is_comment else [word]
            continue
        is_comment = is_comment and "\n" not in word
        while part and (part[0] in BEFORE or re.fullmatch(r"\w+=.*", part[0], re.DOTALL)):
            part = part[1:]
        name = os.path.basename(part[0]) if part else ""
        if name in ("cd", "pushd"):
            folder = place_of(folder, next((p for p in part[1:] if not p.startswith("-")), "~"))
        elif name in SHELLS and "-c" in part[:-1]:
            found += find_commands({"command": part[part.index("-c") + 1], "folder": folder}, gated)
        elif name in WITH_VALUE:
            called, place = read_call(part, folder)
            command = next((g for g in gated if called[: len(g.split())] == g.split()), "")
            if command and "--dry-run" not in part and "--help" not in part:
                found.append((command, os.path.normpath(place)))
        part = []
        for sign in word:                       # ( cd x && git commit ) leaves the folder of the rest alone
            if sign == "(":
                outside.append(folder)
            elif sign == ")" and outside:
                folder = outside.pop()
    return found
