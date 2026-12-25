"""Every state and outcome of the linter. Names only, no logic."""
from enum import Enum, auto


class State(Enum):
    Receiving = auto()
    Guarding = auto()
    Installing = auto()
    Testing = auto()
    Scanning = auto()
    CheckingDfaDag = auto()
    CheckingControllerGateway = auto()
    CheckingDrawings = auto()
    Reporting = auto()
    Done = auto()


class Outcome(Enum):
    NeedsFiles = auto()
    NeedsAnswer = auto()
    NeedsDrawings = auto()
    NeedsGuard = auto()
    NeedsInstall = auto()
    Guarded = auto()
    Installed = auto()
    Tested = auto()
    IsDfaDag = auto()
    IsControllerGateway = auto()
    Checked = auto()
    Reported = auto()
    Failed = auto()
