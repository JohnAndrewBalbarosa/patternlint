"""One box and one curve of a picture."""
from html import escape as html_escape


def escape(text: str) -> str:
    """Safe inside XML, where control characters are not allowed at all."""
    return html_escape("".join(c if c.isprintable() or c == "\n" else "?" for c in text))


def box(x: float, y: float, w: float, label: str, kind: str = "", h: float = 34, tip: str = "") -> str:
    title = f"<title>{escape(tip)}</title>" if tip else ""
    size = f' textLength="{w - 12:.0f}" lengthAdjust="spacingAndGlyphs"' if len(label) * 7.4 > w - 8 else ""
    return (f'<g>{title}<rect class="b {kind}" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="7"/>'
            f'<text x="{x + w / 2:.0f}" y="{y + h / 2 + 4.5:.0f}"{size}>{escape(label)}</text></g>')


def curve(a: tuple[float, float], b: tuple[float, float], kind: str = "e", tip: str = "") -> str:
    middle = (a[0] + b[0]) / 2
    return (f'<path class="{kind}" d="M{a[0]:.0f} {a[1]:.0f}C{middle:.0f} {a[1]:.0f} {middle:.0f} {b[1]:.0f} {b[0]:.0f} {b[1]:.0f}">'
            f"<title>{escape(tip)}</title></path>")
