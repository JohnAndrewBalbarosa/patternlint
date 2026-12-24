"""WritePort on a terminal and the project folder."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class Terminal:
    def show(self, text: str) -> None:
        try:
            print(text, flush=True)
        except BrokenPipeError:             # the reader (head, less) closed early
            sys.stdout = None

    def warn(self, text: str) -> None:
        print(text, file=sys.stderr)

    def save_visuals(self, folder: str, files: dict[str, str]) -> None:
        """Written even when nothing changed, because the date is what says they are up to date."""
        for name, text in files.items():
            target = Path(folder, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, "utf-8")

    def install(self, plan: dict) -> None:
        for path, text in plan["write"].items():
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            backup = Path(f"{path}.bak-patternlint")            # the first one stays: it is from before we came
            if path in plan["backup"] and target.is_file() and not backup.exists():
                shutil.copy2(target, backup)
            real = target.resolve()                             # settings.json may be a link into a dotfiles folder
            fresh = real.with_name(real.name + ".new")          # written beside it, then swapped in one step
            fresh.write_text(text, "utf-8")
            if real.is_file():
                shutil.copymode(real, fresh)
            os.replace(fresh, real)
        for path in plan["remove"]:
            Path(path).unlink(missing_ok=True)
        for path in map(Path, plan["empty"]):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        for path, target in plan["link"].items():
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).unlink(missing_ok=True)
            Path(path).symlink_to(target)

    def try_claude(self, prompt: str, files: dict[str, str], look_for: str) -> dict:
        """Lets Claude Code do one small edit in an empty folder and says whether our hook ran there."""
        with tempfile.TemporaryDirectory(prefix="patternlint-test-") as folder:
            self.save_visuals(folder, files)
            command = ["claude", "-p", prompt, "--model", "haiku", "--allowedTools", "Write,Edit,Read",
                       "--no-session-persistence", "--max-budget-usd", "0.25"]
            try:
                done = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired) as error:
                return {"found": False, "said": str(error)}
            return {"found": Path(folder, look_for).is_file(), "said": (done.stdout or done.stderr).strip()[-300:]}

    def save_baseline(self, project: str, keys: tuple[str, ...]) -> None:
        Path(project, "patternlint.baseline.json").write_text(json.dumps(sorted(keys), indent=1) + "\n")
