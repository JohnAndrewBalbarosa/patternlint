"""Takes the path and the settings out of the Job."""
from machine.job import Job


def pre(job: Job) -> dict:
    return {"path": job.options["path"], "config": job.config}
