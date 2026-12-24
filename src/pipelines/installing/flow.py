"""Installing: check the package first, then write everything in one place, the post."""
from pipelines.installing import post, pre
from pipelines.installing.build_plan import build_plan
from pipelines.installing.check_package import check_package
from shared.nodes.load_installation import load_installation


def installing(job, ports):
    removing = pre.pre(job)
    now = load_installation(ports.read)
    problems = check_package(now, removing)
    plan = build_plan(now, problems, removing)
    return post.post(job, problems, plan, ports.write)
