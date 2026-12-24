"""Splits a file name into the name itself and its thread tag."""
import re
from pathlib import PurePosixPath

TAGS = ("threaded", "threadsafe")
EXEMPT_DOTS = {"config", "d", "test", "e2e", "spec"}


def name_parts(path: str) -> tuple[str, str, str]:
    """(stem, tag, bad tag). resize.threaded.rs and resize_threaded.py both give ("resize", "threaded", "")."""
    pure = PurePosixPath(path)
    stem, *dots = pure.name[: -len(pure.suffix)].split(".")
    if pure.suffix == ".py":
        if dots:
            return stem, "", ".".join(dots)
        found = re.fullmatch(rf"(.+)_({'|'.join(TAGS)})", stem)
        return (found[1], found[2], "") if found else (stem, "", "")
    if not dots or (len(dots) == 1 and dots[0] in EXEMPT_DOTS):
        return stem, "", ""
    if len(dots) == 1 and dots[0] in TAGS:
        return stem, dots[0], ""
    return stem, "", ".".join(dots)


def module_parts(path: str) -> list[str]:
    """The folders and the name other files import it by: the tag is dropped, api.config.ts stays api.config."""
    *folders, name = path.split("/")
    return [*folders, re.sub(rf"\.(?:{'|'.join(TAGS)})$", "", name.rsplit(".", 1)[0])]
