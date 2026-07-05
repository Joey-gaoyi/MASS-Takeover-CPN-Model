from dataclasses import dataclass
from .colors import *

# Section 4: Places and the initial marking

@dataclass(frozen=True)
class Marking:
    phase: str
    hold_as: int
    hold_ro: int
    hold_oc: int
    valid_as: int
    valid_ro: int
    valid_oc: int
    comms: int
    receiver: str
    record: str
    ack: str
    risk: str

    def to_key(self) -> tuple:
        """Returns a canonical key for the marking."""
        return (self.phase, self.hold_as, self.hold_ro, self.hold_oc,
                self.valid_as, self.valid_ro, self.valid_oc, self.comms,
                self.receiver, self.record, self.ack, self.risk)

INITIAL_MARKING = Marking(
    phase=S0, hold_as=1, hold_ro=0, hold_oc=0,
    valid_as=1, valid_ro=1, valid_oc=1, comms=1,
    receiver=NONE_RCV, record=EMPTY, ack=NO, risk=R0
)
