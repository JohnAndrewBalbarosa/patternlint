"""Takes the options out of the Job."""
from machine.job import Job


def pre(job: Job) -> dict:
    return job.options
