"""Loads the project around each command: its settings, its history and its pictures."""
from dataclasses import dataclass

from machine.job import Visuals
from ports.read import ReadPort


@dataclass(frozen=True)
class Project:
    command: str
    folder: str
    follows: bool           # it has a patternlint.toml
    has_commits: bool
    visuals: Visuals


def load_projects(settings: dict, commands: list[tuple[str, str]], read: ReadPort) -> list[Project]:
    projects = []
    for command, folder in commands:
        try:
            top, has_commits = read.repository(folder)
            place, own = read.project_config(folder, None)
        except OSError:                     # the folder does not exist yet, git will say so itself
            continue
        except ValueError:                  # a broken patternlint.toml does not open the gate
            place, own = top, {"visuals": {}}
        place = place if own else top
        visuals = settings["visuals"] | own.get("visuals", {})
        exclude = (*settings["exclude"], *own.get("exclude", []))
        projects.append(Project(command, place, bool(own), has_commits, read.visuals(place, visuals["folder"], exclude)))
    return projects
