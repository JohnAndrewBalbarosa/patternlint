"""patternlint: checks that code follows its design pattern. This file is the DFA and the setup, nothing else."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from adapters.console.terminal import Terminal
from adapters.files.disk import Disk
from machine import gate, pipelines
from machine.job import Job
from machine.state import State
from ports.ports import Ports


def main(argv: list[str]) -> int:
    ports = Ports(read=Disk(Path(__file__).resolve().parent / "config"), write=Terminal())
    job, state = Job(argv=tuple(argv)), State.Receiving
    while state is not State.Done:
        job, outcome = pipelines.run(state, job, ports)
        state = gate.next_state(state, outcome)
    return job.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
