"""Common rules on file names: spelling, vague names, tags."""
import posixpath
import re

from machine.job import Finding, Unit


def check_names(units: tuple[Unit, ...], config: dict) -> list[Finding]:
    found, folders = [], {}
    vague = set(config["vague_names"])
    for unit in units:
        *parents, _ = unit.path.split("/")
        allowed = r"_*[a-z0-9]+(_[a-z0-9]+)*_*" if unit.lang != "typescript" else r"[a-z0-9]+([_-][a-z0-9]+)*|\[.*\]"
        if not re.fullmatch(allowed, unit.stem):
            found.append(Finding("common/snake-case", unit.path, 1, f"file name '{unit.stem}' is not snake_case"))
        for depth, folder in enumerate(parents, 1):
            folders.setdefault("/".join(parents[:depth]), (folder, unit, allowed))
        if unit.stem in vague:
            found.append(Finding("common/vague-name", unit.path, 1, f"'{unit.stem}' does not say what the file does"))
        if unit.bad_tag:
            found.append(Finding("common/bad-tag", unit.path, 1, f"unknown tag '{unit.bad_tag}'"))
        if unit.error:
            found.append(Finding("common/parse-error", unit.path, 1, unit.error))
    for path, (folder, unit, allowed) in folders.items():
        if not re.fullmatch(allowed + r"|\(.*\)|@\w+", folder):
            found.append(Finding("common/snake-case", unit.path, 1, f"folder name '{path}' is not snake_case"))
        if folder in vague:
            found.append(Finding("common/vague-name", unit.path, 1, f"folder '{path}' does not say what is inside"))
    return found + rust_paths(units)


def rust_paths(units: tuple[Unit, ...]) -> list[Finding]:
    rust = [u for u in units if u.lang == "rust"]
    declared = [(name, path, unit, line) for unit in rust for name, path, line in unit.rust_mods]
    found = []
    for unit in (u for u in rust if u.tag):
        name = unit.path.rsplit("/", 1)[-1]
        full = [*unit.path.split("/")[:-1], *([unit.stem] if unit.stem != "mod" else [])]
        if not any(p and posixpath.normpath(p) == unit.path for _, p, _, _ in declared):
            near = next(((u, line) for m, _, u, line in declared if m == ".".join(full)), None)
            where, line = (near[0].path, near[1]) if near else (unit.path, 1)
            found.append(Finding("common/rust-path", where, line, f'mod {full[-1]}; needs #[path = "{name}"] to find {unit.path}'))
    return found
