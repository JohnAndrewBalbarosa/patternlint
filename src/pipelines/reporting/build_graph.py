"""Draws the pictures from the code: an SVG to look at, UML for programs, and a page that shows them all."""
from dataclasses import dataclass, field
from html import escape

from shared.nodes.draw_graph import draw_graph
from shared.nodes.draw_uml import draw_uml


@dataclass(frozen=True)
class Pictures:
    folder: str = ""
    files: dict[str, str] = field(default_factory=dict)


def page(result, names: list[str]) -> str:
    images = "\n".join(f'<h2>{escape(n)}</h2>\n<div><object data="{escape(n)}" type="image/{"svg+xml" if n.endswith(".svg") else "png"}">'
                       f"</object></div>" for n in names)
    title = escape(result.config["project"].rsplit("/", 1)[-1])
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{title}: visuals</title><style>body{{margin:0;padding:24px;background:#101418;color:#e9eef1;font:16px system-ui,sans-serif}}"
            f"h2{{color:#58c4dd}}div{{overflow:auto;border:1px solid #33414c;border-radius:10px;margin-bottom:28px}}</style></head><body>\n"
            f"<h1>{title}</h1>\n<p>graph.svg is drawn from the code by patternlint. Do not edit it by hand.</p>\n{images}\n</body></html>\n")


def build_graph(result, filtered) -> Pictures:
    if result.error or not result.units or result.command not in ("graph", "check", "hook"):
        return Pictures()
    if result.options.get("out"):
        return Pictures(".", {result.options["out"]: draw_graph(result.units, result.config, filtered.everywhere)})
    if result.command != "graph" and (not result.config["follows"] or result.options.get("no_draw")):
        return Pictures()                   # someone else's project: look, do not write
    settings = result.config["visuals"]
    others = [n for n, _ in result.visuals.files if n.endswith(tuple(settings["images"])) and n != "graph.svg"]
    return Pictures(f"{result.config['project']}/{settings['folder']}", {
        "graph.svg": draw_graph(result.units, result.config, filtered.everywhere),
        "graph.puml": draw_uml(result.units, result.config),
        "index.html": page(result, ["graph.svg", *others]),
    })
