"""Testing: read back what was installed, then let Claude itself try it."""
from pipelines.testing import post, pre
from pipelines.testing.build_trial import build_trial
from pipelines.testing.check_installation import check_installation
from shared.nodes.load_installation import load_installation


def testing(job, ports):
    options = pre.pre(job)
    now = load_installation(ports.read)
    results = check_installation(now, options)
    trial = build_trial(now, options)
    return post.post(job, results, trial, ports.write)
