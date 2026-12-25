"""Every state has a proper name and one pipeline with the same name."""
import re

from machine.job import Finding
from shared.nodes.dag_project import DagProject, snake


def check_states(project: DagProject) -> list[Finding]:
    found, states = [], project.states
    stops = set(project.settings["terminal"]) | set(project.settings["parked"])
    folders = {snake(state): state for state in states}
    for state, (path, line) in states.items():
        if state in stops:
            continue
        if not re.fullmatch(r"[A-Z][a-z]*ing([A-Z][a-z0-9]*)*", state):
            found.append(Finding("dag/state-name", path, line, f"'{state}' is not PascalCase starting with an -ing word"))
        if snake(state) not in project.pipelines:
            found.append(Finding("dag/state-no-pipeline", path, line, f"{state} has no pipelines/{snake(state)}/"))
    for name, files in project.pipelines.items():
        if states and name not in folders:
            found.append(Finding("dag/pipeline-no-state", next(iter(files.values())).path, 1, f"pipelines/{name} has no state"))
    return found
