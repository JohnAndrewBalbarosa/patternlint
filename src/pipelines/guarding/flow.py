"""Guarding: may this git or gh command run? Not without an up-to-date picture of the project."""
from pipelines.guarding import post, pre
from pipelines.guarding.check_plan import check_plan
from pipelines.guarding.find_commands import find_commands
from pipelines.guarding.load_projects import load_projects
from pipelines.guarding.load_request import load_request


def guarding(job, ports):
    settings = pre.pre(job)
    request = load_request(ports.read)
    commands = find_commands(request, settings["visuals"]["gated"])
    projects = load_projects(settings, commands, ports.read)
    findings = check_plan(settings, projects)
    return post.post(job, findings)
