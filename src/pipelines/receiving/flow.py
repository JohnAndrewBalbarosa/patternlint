"""Receiving: what is being asked?"""
from pipelines.receiving import post, pre
from pipelines.receiving.load_settings import load_settings
from pipelines.receiving.pick_command import pick_command


def receiving(job, ports):
    argv = pre.pre(job)
    command = pick_command(argv)
    settings = load_settings(command, ports.read)
    return post.post(job, command, settings)
