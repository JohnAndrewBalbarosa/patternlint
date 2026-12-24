"""Takes out the one thing this pipeline needs: are we installing or removing?"""
from machine.job import Job


def pre(job: Job) -> bool:
    return job.command == "uninstall"
