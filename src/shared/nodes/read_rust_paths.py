"""Finds which project file a Rust path points to: use lines, mod lines and paths written in the middle of the code."""
import re

from machine.job import Import
from shared.nodes.name_parts import name_parts
from shared.nodes.read_flow import closing, split_args

PATH = re.compile(r"(?<![\w:])[a-z_]\w*(?:::\w+)+")
VENDORS = re.compile(r"(?:reqwest|rusqlite|sqlx|serenity|hyper|twilight_http|(?:std|tokio)::(?:process::Command|net))(?=::|$)")
MOD = re.compile(r"\bmod\s+(\w+)\s*([;{])")
PATH_LINE = re.compile(r'#\[path\s*=\s*"([^"]+)"\]\s*(?:#\[[^\]]*\]\s*)*(?:pub(?:\([^)]*\))?\s+)?$')


def rust_uses(tree: str, prefix: tuple = ()) -> list[tuple[str, str]]:
    """use a::{b, c::{d as e}} gives (a::b, b) and (a::c::d, e): the path, and its name in this file."""
    tree = re.sub(r"\s+", "", re.sub(r"\s+as\s+(\w+)", r"@\1", tree))
    head, brace, tail = tree.partition("{")
    if brace:
        inside = tail[: closing("{" + tail, 0) - 1]
        return [u for part in split_args(inside) for u in rust_uses(part, (*prefix, *filter(None, head.split("::"))))]
    head, _, alias = head.partition("@")
    parts = [*prefix, *filter(None, head.split("::"))]
    if parts[-1] == "self" and len(parts) > 1:
        parts = parts[:-1]
    # use check_channel::*; brings in check_channel(), because a node has the name of its file
    return [("::".join(parts), alias or (parts[-2] if parts[-1] == "*" and len(parts) > 1 else parts[-1]))]


def rust_target(module: str, here: list[str], modules: dict[str, str]) -> str | None:
    """here: the module this path is written in."""
    parts, base = module.split("::"), here
    if parts[0] == "crate":
        base = []
    elif parts[0] not in ("self", "super") and ".".join([*here, parts[0]]) not in modules:
        return None
    for part in parts:
        base = base[:-1] if part == "super" else base
    full = [*base, *(p for p in parts if p not in ("crate", "self", "super"))]
    return next((modules[key] for end in range(len(full), len(base), -1) if modules.get(key := ".".join(full[:end]))), None)


def read_rust_paths(path: str, code: str, text: str, modules: dict[str, str]) -> tuple[list[Import], dict[str, str], list]:
    """The imports, which file each name comes from, and the mod lines as (full module, #[path] file, line)."""
    folder, name = path.split("/")[:-1], path.split("/")[-1]
    is_root = name in ("main.rs", "lib.rs") and folder[-1:] in ([], ["src"])        # deeper down, main is a module like any other
    home = folder if is_root or name.startswith("mod.") else [*folder, name_parts(path)[0]]
    line_of = lambda at: code.count("\n", 0, at) + 1
    blocks = [(m.start(), closing(code, m.end() - 1), m[1]) for m in MOD.finditer(code) if m[2] == "{"]
    here = lambda at: [*home, *(block for start, end, block in blocks if start < at < end)]
    imports, names, mods = [], {}, []
    for mod in (m for m in MOD.finditer(code) if m[2] == ";"):
        inside = here(mod.start())
        attribute = PATH_LINE.search(text[: mod.start()])
        base = inside if len(inside) > len(home) else folder          # where Rust starts to look for #[path]
        mods.append((".".join([*inside, mod[1]]), "/".join([*base, attribute[1]]) if attribute else "", line_of(mod.start())))
        names[mod[1]] = modules.get(".".join([*inside, mod[1]]))
    rest = code
    for use in re.finditer(r"\buse\s+([^;]+);", code):
        rest = rest[: use.start()] + re.sub(r"[^\n]", " ", use[0]) + rest[use.end():]
        for module, name in rust_uses(use[1]):
            target = rust_target(module, here(use.start()), modules)
            imports.append((module, line_of(use.start()), target, name))
            names[name] = target
    for m in PATH.finditer(rest):
        target = rust_target(m[0], here(m.start()), modules)
        if target or VENDORS.match(m[0]):
            imports.append((m[0], line_of(m.start()), target, ""))
            names.setdefault(m[0].replace("::", "."), target)
    used = set(re.findall(r"\w+", rest))
    found = [Import(module, line, target, used=not name or name in used or module.endswith("*")) for module, line, target, name in imports]
    return list(dict.fromkeys(found)), names, mods
