"""Takes only the settings out of the Job."""
from machine.job import Job


def pre(job: Job) -> dict:
    return job.config
