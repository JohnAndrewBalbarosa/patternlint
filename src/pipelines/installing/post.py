"""Writes the plan, or nothing at all when the check found a problem."""
from dataclasses import replace

from machine.job import Job
from machine.state import Outcome


def post(job: Job, problems: list[str], plan: dict, write) -> tuple[Job, Outcome]:
    if problems:
        return replace(job, error="nothing was changed: " + "; ".join(problems)), Outcome.Failed
    write.install(plan)
    return job, Outcome.Installed
