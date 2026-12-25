"""New projects and projects with a patternlint.toml need their pictures. Older projects are left alone."""
from dataclasses import replace

from machine.job import Finding
from shared.nodes.check_plans import check_plans
from shared.nodes.check_visuals import check_visuals


def check_plan(settings: dict, projects: list) -> list[Finding]:
    found = []
    for project in projects:
        if project.follows or not project.has_commits:
            for finding in [*check_visuals(project.visuals, settings["visuals"]), *check_plans(project.plans, project.config)]:
                found.append(replace(finding, path=f"{project.folder}/{finding.path}",
                                     message=f"{project.command} stopped: {finding.message}"))
    return found
