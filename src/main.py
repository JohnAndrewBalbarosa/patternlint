"""patternlint: checks that code follows its design pattern. This file is the DFA and the setup, nothing else."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from adapters.console.terminal import Terminal
from adapters.files.disk import Disk
from machine import gate
from machine.job import Job
from machine.state import State
from pipelines.checking_controller_gateway.flow import checking_controller_gateway
from pipelines.checking_dfa_dag.flow import checking_dfa_dag
from pipelines.guarding.flow import guarding
from pipelines.installing.flow import installing
from pipelines.receiving.flow import receiving
from pipelines.reporting.flow import reporting
from pipelines.scanning.flow import scanning
from pipelines.testing.flow import testing
from ports.ports import Ports

PIPELINES = {
    State.Receiving: receiving,
    State.Guarding: guarding,
    State.Installing: installing,
    State.Testing: testing,
    State.Scanning: scanning,
    State.CheckingDfaDag: checking_dfa_dag,
    State.CheckingControllerGateway: checking_controller_gateway,
    State.Reporting: reporting,
}


def main(argv: list[str]) -> int:
    ports = Ports(read=Disk(Path(__file__).resolve().parent / "config"), write=Terminal())
    job, state = Job(argv=tuple(argv)), State.Receiving
    while state is not State.Done:
        job, outcome = PIPELINES[state](job, ports)
        state = gate.next_state(state, outcome)
    return job.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
