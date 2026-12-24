"""Parses every file, then reads the DAG of each flow file."""
from dataclasses import replace

from machine.job import Unit
from shared.nodes.name_parts import module_parts
from shared.nodes.parse_braces import parse_braces
from shared.nodes.parse_python import parse_python
from shared.nodes.read_flow import read_flow

FLOW_NAMES = ("flow", "mod", "index")


def module_names(files: dict[str, str]) -> dict[str, str]:
    """a.b.c -> its file. Rust and TypeScript modules drop the tag, a folder answers for its __init__, mod or index.
    A folder without such a file is there too, with an empty path, because Rust can declare it in another file."""
    names = {}
    for path in files:
        parts = module_parts(path)
        if parts[-1] in ("__init__", "mod", "index") and len(parts) > 1:
            names.setdefault(".".join(parts[:-1]), path)
        names[".".join(parts)] = path
    folders = {".".join(path.split("/")[:depth]) for path in files for depth in range(1, path.count("/") + 1)}
    return dict.fromkeys(folders, "") | names


def entry_of(folder: str, bodies: dict) -> str:
    """The function that is the flow: named like the folder, or run or flow, or else the first one."""
    wanted = folder.replace("-", "_").replace("_", "")
    alike = next((name for name in bodies if name.lower().replace("_", "") == wanted), None)
    return alike or next((name for name in ("run", "flow", *bodies) if name in bodies), "")


def parse_files(files: dict[str, str]) -> tuple[Unit, ...]:
    modules, units = module_names(files), []
    for path, text in files.items():
        unit, parts = (parse_python if path.endswith(".py") else parse_braces)(path, text, modules)
        folders = path.split("/")
        if parts and len(folders) == 3 and folders[0] == "pipelines" and unit.stem in FLOW_NAMES:
            inside = "/".join(folders[:2]) + "/"
            steps = {name: target for name, target in parts["names"].items()
                     if target and target != path and target.startswith((inside, "shared/", "mediators/"))}
            entry = entry_of(folders[1], parts["bodies"])
            unit = replace(unit, flow=read_flow(parts["bodies"], steps, entry, parts["decisions"]))
        units.append(unit)
    return tuple(units)
