"""The phase gate: every transition of the machine, in one table."""
from machine.state import Outcome, State

NEXT = {
    (State.Receiving, Outcome.NeedsFiles): State.Scanning,
    (State.Receiving, Outcome.NeedsAnswer): State.Reporting,
    (State.Receiving, Outcome.NeedsDrawings): State.CheckingDrawings,
    (State.Receiving, Outcome.NeedsGuard): State.Guarding,
    (State.Receiving, Outcome.NeedsInstall): State.Installing,
    (State.Receiving, Outcome.Failed): State.Reporting,
    (State.Guarding, Outcome.Guarded): State.Reporting,
    (State.Installing, Outcome.Installed): State.Testing,
    (State.Installing, Outcome.Failed): State.Reporting,
    (State.Testing, Outcome.Tested): State.Reporting,
    (State.Scanning, Outcome.IsDfaDag): State.CheckingDfaDag,
    (State.Scanning, Outcome.IsControllerGateway): State.CheckingControllerGateway,
    (State.Scanning, Outcome.Failed): State.Reporting,
    (State.CheckingDfaDag, Outcome.Checked): State.Reporting,
    (State.CheckingControllerGateway, Outcome.Checked): State.Reporting,
    (State.CheckingDrawings, Outcome.Checked): State.Reporting,
    (State.CheckingDrawings, Outcome.Failed): State.Reporting,
    (State.Reporting, Outcome.Reported): State.Done,
}


def next_state(state: State, outcome: Outcome) -> State:
    return NEXT[state, outcome]
