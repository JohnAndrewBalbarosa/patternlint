"""Runs the trial and writes the report."""
from dataclasses import replace

from machine.job import Job
from machine.state import Outcome


def post(job: Job, results: list[tuple[str, bool]], trial: dict, write) -> tuple[Job, Outcome]:
    if trial and all(good for _, good in results):
        write.show("Testing with Claude, this can take a minute...")
        answer = write.try_claude(trial["prompt"], trial["files"], trial["look_for"])
        said = "" if answer["found"] else f" (Claude said: {answer['said']})"
        results = [*results, ("Claude edited a file and the hook drew the picture" + said, answer["found"])]
    good = all(ok for _, ok in results)
    lines = [f"{'ok    ' if ok else 'FAILED'}  {what}" for what, ok in results]
    if job.command == "install" and not trial:
        lines.append("skipped  the test with Claude")
    last = "Done. Open a new Claude session to use /patternlint." if job.command == "install" else "Removed."
    lines.append(last if good else "Not working yet, see the line that failed. The old settings are in settings.json.bak-patternlint.")
    return replace(job, answer="\n".join(lines), exit_code=0 if good else 2), Outcome.Tested
