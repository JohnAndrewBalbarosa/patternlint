"""Folder and file structure."""
from machine.job import Finding
from shared.nodes.dag_project import DagProject


def check_dag_places(project: DagProject) -> list[Finding]:
    found, stems = [], {unit.path.rsplit(".", 1)[0].split(".")[0]: unit for unit in project.units}
    for needed in ("main", "machine/state", "machine/gate", "machine/job", "machine/pipelines"):
        if needed not in stems:
            found.append(Finding("dag/missing-file", needed, 1, f"{needed} does not exist"))
    allowed = set(project.settings["folders"])
    for unit in project.units:
        folders = unit.path.split("/")[:-1]
        if not folders:
            if project.roles[unit.path] != "main":
                found.append(Finding("dag/unknown-place", unit.path, 1, "only main belongs at the top level"))
        elif folders[0] not in allowed:
            found.append(Finding("dag/unknown-place", unit.path, 1, f"'{folders[0]}/' is not a folder of this pattern"))
        elif folders[0] == "shared" and project.roles[unit.path] == "other":
            found.append(Finding("dag/unknown-place", unit.path, 1, "shared/ only has nodes/ and effects/"))
        elif folders[0] == "pipelines" and len(folders) > 2:
            found.append(Finding("dag/deep-folder", unit.path, 1, f"{'/'.join(folders)} is a folder inside a pipeline"))
        elif folders[0] == "pipelines" and len(folders) == 1 and project.roles[unit.path] != "index":
            found.append(Finding("dag/unknown-place", unit.path, 1, "a step must be inside pipelines/<state>/"))
    for name, files in project.pipelines.items():
        for part in ("flow", "pre", "post"):
            if part not in files:
                found.append(Finding("dag/pipeline-parts", next(iter(files.values())).path, 1, f"pipelines/{name} has no {part}"))
    return found
