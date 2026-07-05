from .environment import ENVIRONMENT_EVENTS
from .protocol import PROTOCOL_TRANSITIONS

# Fixed order of enumeration for determinism
TRANSITIONS = ENVIRONMENT_EVENTS + PROTOCOL_TRANSITIONS
