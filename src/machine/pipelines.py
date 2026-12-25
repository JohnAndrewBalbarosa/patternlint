"""Which pipeline runs in which state. Nothing else knows the pipelines."""
from machine.job import Job
from machine.state import Outcome, State
from pipelines.checking_controller_gateway.flow import checking_controller_gateway
from pipelines.checking_dfa_dag.flow import checking_dfa_dag
from pipelines.checking_drawings.flow import checking_drawings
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
    State.CheckingDrawings: checking_drawings,
    State.Reporting: reporting,
}


def run(state: State, job: Job, ports: Ports) -> tuple[Job, Outcome]:
    return PIPELINES[state](job, ports)
