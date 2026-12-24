"""ReadPort on the local disk."""
import fnmatch
import json
import os
import shutil
import sys
import tomllib
from pathlib import Path

from machine.job import Visuals

CONFIG = "patternlint.toml"
EXTENSIONS = (".py", ".rs", ".ts", ".tsx")
SKIP = {".git", "node_modules", "target", "__pycache__", ".venv", "venv", "dist", "build", ".next"}


class Disk:
    def __init__(self, tool_dir: Path):
        self.tool_dir = tool_dir

    def tool_config(self) -> dict:
        settings = tomllib.loads((self.tool_dir / "defaults.toml").read_text())
        settings["rules"] = {}
        for path in sorted((self.tool_dir / "rules").glob("*.toml")):
            pack = tomllib.loads(path.read_text())
            settings["rules"] |= {f"{path.stem}/{name}": rule for name, rule in pack.items()}
        return settings

    def project_config(self, path: str, config_path: str | None) -> tuple[str, dict]:
        """The project folder (nearest one up with patternlint.toml, else the path itself) and its settings."""
        start = Path(path).resolve()
        if not start.exists():
            raise FileNotFoundError(f"no such path: {path}")
        folder = start if start.is_dir() else start.parent
        if config_path:
            return str(folder), tomllib.loads(Path(config_path).read_text("utf-8-sig"))
        for place in (folder, *folder.parents):
            if (place / CONFIG).is_file():
                return str(place), tomllib.loads((place / CONFIG).read_text("utf-8-sig"))
        return str(folder), {}

    def source_paths(self, root: str, exclude: tuple[str, ...]) -> dict[str, Path]:
        """Links that point nowhere, like the lock files of Emacs, are left out."""
        files = {}
        for folder, folders, names in os.walk(root):
            folders[:] = sorted(f for f in folders if f not in SKIP and not f.startswith("."))
            for name in sorted(names):
                path = Path(folder, name)
                relative = path.relative_to(root).as_posix()
                if name.endswith(EXTENSIONS) and path.is_file() and not name.endswith(".d.ts") \
                        and not any(fnmatch.fnmatch(relative, pattern) for pattern in exclude):
                    files[relative] = path
        return files

    def source_files(self, root: str, exclude: tuple[str, ...]) -> dict[str, str]:
        return {name: path.read_text(encoding="utf-8-sig", errors="replace") for name, path in self.source_paths(root, exclude).items()}

    def visuals(self, project: str, folder: str, exclude: tuple[str, ...]) -> Visuals:
        place = Path(project, folder)
        files = [(p.name, p.stat().st_mtime) for p in sorted(place.iterdir()) if p.is_file() and p.stat().st_size] \
            if place.is_dir() else []
        code = [(path.stat().st_mtime, name) for name, path in self.source_paths(project, exclude).items()]
        date, newest = max(code, default=(0.0, ""))
        return Visuals(folder, tuple(files), newest, date)

    def repository(self, folder: str) -> tuple[str, bool]:
        """The top folder of the git repository around this folder, and whether it already has a commit."""
        start = Path(folder).resolve()
        for place in (start, *start.parents):
            git = place / ".git"
            if git.is_file():                       # a worktree or submodule: it belongs to a repository with history
                return str(place), True
            if git.is_dir():
                heads = git / "refs" / "heads"
                return str(place), (git / "packed-refs").is_file() or any(p.is_file() for p in heads.rglob("*"))
        return str(start), False

    def installation(self) -> dict:
        """Where this package is, where Claude Code keeps its settings, and what is in them now."""
        package = self.tool_dir.parents[1]
        env = package / ".env"
        lines = [line.removeprefix("export ").partition("=") for line in env.read_text().splitlines()] if env.is_file() else []
        named = {name.strip(): value for name, _, value in lines}
        folder = named.get("CLAUDE_CONFIG_DIR", "").strip().strip("\"'") or os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"
        claude = Path(folder).expanduser()
        settings = claude / "settings.json"
        skill = package / "claude" / "SKILL.md"
        link = Path("~/.local/bin/patternlint").expanduser()
        return {
            "package": str(package), "claude": str(claude), "claude_exists": claude.is_dir(),
            "source": ".env" if named.get("CLAUDE_CONFIG_DIR") else "CLAUDE_CONFIG_DIR" if os.environ.get("CLAUDE_CONFIG_DIR") else "default",
            "settings": settings.read_text("utf-8") if settings.is_file() else "{}",
            "has_backup": Path(f"{settings}.bak-patternlint").is_file(),
            "files": [name for name in ("bin/patternlint", "src/main.py", "src/config/defaults.toml", "claude/SKILL.md")
                      if (package / name).is_file()],
            "skill": skill.read_text() if skill.is_file() else "",
            "installed_skill": (claude / "skills/patternlint/SKILL.md").read_text()
            if (claude / "skills/patternlint/SKILL.md").is_file() else "",
            "link": str(link), "link_target": str(link.resolve()) if link.exists() else "",
            "link_taken": link.exists() and not link.is_symlink(), "has_claude": bool(shutil.which("claude")),
        }

    def baseline(self, project: str) -> tuple[str, ...]:
        path = Path(project, "patternlint.baseline.json")
        keys = json.loads(path.read_text("utf-8")) if path.is_file() else []
        if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
            raise ValueError(f"{path.name} is not a list of accepted problems, make it again with --save-baseline")
        return tuple(keys)

    def hook_input(self) -> dict:
        given = json.loads(sys.stdin.read() or "{}")
        if not isinstance(given, dict):
            raise ValueError("the hook input is not a JSON object")
        path = (given.get("tool_input") or {}).get("file_path")
        return given | {"tool_input": given["tool_input"] | {"file_path": str(Path(path).resolve())}} if path else given
