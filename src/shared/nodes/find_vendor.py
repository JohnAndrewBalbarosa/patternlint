"""Is this import one of the outside libraries that only one place may use?"""


def same_form(name: str) -> str:
    return name.replace("::", ".").replace("/", ".")


def find_vendor(module: str, vendors: list[str]) -> str | None:
    """The vendor from the list that a::b, a.b or a/b belongs to."""
    name = same_form(module)
    return next((v for v in vendors if name == same_form(v) or name.startswith(same_form(v) + ".")), None)
