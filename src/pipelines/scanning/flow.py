"""Scanning: read the files and turn them into facts."""
from pipelines.scanning import post, pre
from pipelines.scanning.load_files import load_files
from pipelines.scanning.load_visuals import load_visuals
from pipelines.scanning.parse_files import parse_files
from pipelines.scanning.pick_pattern import pick_pattern


def scanning(job, ports):
    config = pre.pre(job)
    files = load_files(config, ports.read)
    pattern = pick_pattern(config, files)
    units = parse_files(files)
    visuals = load_visuals(config, ports.read)
    return post.post(job, pattern, units, visuals)
