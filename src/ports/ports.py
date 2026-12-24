"""Both ports together, as main hands them to a pipeline."""
from dataclasses import dataclass

from ports.read import ReadPort
from ports.write import WritePort


@dataclass(frozen=True)
class Ports:
    read: ReadPort
    write: WritePort
