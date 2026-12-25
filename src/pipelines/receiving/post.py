"""Packs the command and settings into the Job."""
from dataclasses import replace

from machine.job import Job
from machine.state import Outcome


def post(job: Job, command: dict, settings: dict) -> tuple[Job, Outcome]:
    job = replace(job, command=command["command"], options=command, rules=settings["rules"], config=settings["config"],
                  error=settings.get("error", ""))
    if job.error:
        return job, Outcome.Failed
    if job.command == "uml":
        return job, Outcome.NeedsDrawings
    if job.command == "gate":
        return job, Outcome.NeedsGuard
    if job.command in ("install", "uninstall"):
        return job, Outcome.NeedsInstall
    if job.command in ("rules", "explain") or settings.get("skip"):
        return job, Outcome.NeedsAnswer
    return job, Outcome.NeedsFiles
