"""JSON files: data/ is read, out/ is written."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def read_json(name: str):
    return json.loads((HERE / "data" / f"{name}.json").read_text(encoding="utf-8"))


def write_json(name: str, content) -> None:
    folder = HERE / "out"
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(content, indent=1), encoding="utf-8")
