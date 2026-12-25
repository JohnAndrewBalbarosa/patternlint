"""Rebuilds js/data.js of the page from the linter itself: rules, its own flow, and what it says about the snippets.

Usage: python3 docs/build.py
"""
import json
import subprocess
import tomllib
from pathlib import Path

from check_examples import run

DOCS = Path(__file__).parent
SHRINK = "\n\ndef shrink(image):\n    return image[::2]\n"
POOL = ("from concurrent.futures import ThreadPoolExecutor\n\n\ndef resize_images(images):\n"
        "    with ThreadPoolExecutor() as pool:\n        return list(pool.map(shrink, images))\n" + SHRINK)
SNIPPETS = [
    ("Pure function", "count_words.py", "def count_words(text):\n    return len(text.split())\n"),
    ("May threads, walang tag", "resize_images.py", POOL),
    ("May threads, may tag", "resize_images_threaded.py", POOL),
    ("Binabago ang global", "count_visits.py", "visits = []\n\n\ndef count_visits(name):\n    visits.append(name)\n    return len(visits)\n"),
    ("Maling threadsafe", "check_author_threadsafe.py", "cache = {}\n\n\ndef check_author(name):\n    cache[name] = True\n    return name in cache\n"),
    ("Rust, shared na counter", "resize_all.threaded.rs", "use rayon::prelude::*;\n\nstatic mut DONE: usize = 0;\n\npub fn resize_all(pages: &[Page]) -> Vec<Page> {\n    pages.par_iter().map(|page| {\n        unsafe { DONE += 1; }\n        shrink(page)\n    }).collect()\n}\n"),
]


def rules() -> list[dict]:
    found = []
    for group in ("common", "uml", "cg", "dag"):
        table = tomllib.loads((DOCS.parent / f"src/config/rules/{group}.toml").read_text())
        found += [{"id": f"{group}/{name}", "group": group, **rule} for name, rule in table.items()]
    return found


def snippet(title: str, name: str, code: str) -> dict:
    path = f"shared/nodes/{name}"
    files = {"patternlint.toml": 'pattern = "dfa-dag"\n', path: code}
    if name.endswith(".rs"):        # the mod line that a tagged Rust file needs
        files["main.rs"] = f'#[path = "{path}"]\nmod {name.split(".")[0]};\n'
    status = next(row for row in run(files, "threads", "--json") if row["path"] == path)
    findings = [f for f in run(files, "check", "--json", "--hints")["findings"] if f["path"] == path]
    return {"title": title, "name": name, "code": code, "status": status["status"], "why": status["why"],
            "findings": [{"rule": f["rule"], "severity": f["severity"], "message": f["message"]} for f in findings]}


def main() -> None:
    flow = subprocess.run(["patternlint", "flow", "--json", str(DOCS.parent)], capture_output=True, text=True, check=True)
    defaults = tomllib.loads((DOCS.parent / "src/config/defaults.toml").read_text())
    data = {"MARGIN": defaults["visuals"]["margin_minutes"], "RULES": rules(), "FLOW": json.loads(flow.stdout), "SNIPPETS": [snippet(*s) for s in SNIPPETS]}
    lines = [f"const {name}={json.dumps(value, ensure_ascii=False, sort_keys=False)};" for name, value in data.items()]
    (DOCS / "js/data.js").write_text("// Made by build.py, do not edit by hand.\n" + "\n".join(lines) + "\n")
    print(f"{len(data['RULES'])} rules, {len(data['FLOW']['states'])} states, {len(SNIPPETS)} snippets")


if __name__ == "__main__":
    main()
