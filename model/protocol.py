from dataclasses import replace
from .marking import Marking
from .config import Config
from .colors import *
from .helpers import *

# Section 7: Protocol transitions

class ProtocolTransition:
    def __init__(self, name: str):
        self.name = name
        self.kind = 'protocol'

    def enabled(self, m: Marking, c: Config) -> bool:
        raise NotImplementedError

    def fire(self, m: Marking, c: Config) -> Marking:
        raise NotImplementedError

class TR1Initiate(ProtocolTransition):
    def __init__(self): super().__init__('TR1_initiate')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase == S0 and switch_needed(m) and not no_receiver(m, c.oc_active)
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, receiver=preferred_receiver(m, c.oc_active), phase=S1)

class TR2Verify(ProtocolTransition):
    def __init__(self): super().__init__('TR2_verify')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase == S1 and party_valid(m, m.receiver)
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, phase=S2)

class TR3aRecordAck(ProtocolTransition):
    def __init__(self): super().__init__('TR3a_record_ack')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase == S2 and party_valid(m, m.receiver)
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, record=PENDING, ack=YES, phase=S3)

class TR3bCommit(ProtocolTransition):
    def __init__(self): super().__init__('TR3b_commit')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase == S3 and m.record == PENDING and m.ack == YES
    def fire(self, m: Marking, c: Config) -> Marking:
        h = holder(m)
        r = m.receiver
        
        changes = {
            'record': EMPTY,
            'ack': NO,
            'receiver': NONE_RCV,
            'phase': S0
        }
        
        if h == AS: changes['hold_as'] = 0
        elif h == RO: changes['hold_ro'] = 0
        elif h == OC: changes['hold_oc'] = 0
        
        if r == AS: changes['hold_as'] = 1
        elif r == RO: changes['hold_ro'] = 1
        elif r == OC: changes['hold_oc'] = 1
        
        return replace(m, **changes)

class TR4RejectAbort(ProtocolTransition):
    def __init__(self): super().__init__('TR4_reject_abort')
    def enabled(self, m: Marking, c: Config) -> bool:
        return (m.phase in {S1, S2} and not party_valid(m, m.receiver) and
                (holder_valid(m) or next_candidate_exists(m, c.oc_active)))
    def fire(self, m: Marking, c: Config) -> Marking:
        if holder_valid(m):
            return replace(m, phase=S0, receiver=NONE_RCV)
        else:
            return replace(m, receiver=next_candidate(m, c.oc_active), phase=S1)

class TR5Expedited(ProtocolTransition):
    def __init__(self): super().__init__('TR5_expedited')
    def enabled(self, m: Marking, c: Config) -> bool:
        return (m.phase in {S0, S1, S2} and m.risk == R2 and oc_valid(m) and
                c.oc_active and fallback_context(m))
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, receiver=OC, record=PENDING, ack=YES, phase=S3)

class TR6Fallback(ProtocolTransition):
    def __init__(self): super().__init__('TR6_fallback')
    def enabled(self, m: Marking, c: Config) -> bool:
        return (m.phase in {S0, S1, S2} and fallback_context(m) and
                no_receiver(m, c.oc_active) and fallback_covers(m, c.fallback_covers_comms_down))
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, phase=F, receiver=NONE_RCV, record=EMPTY, ack=NO)

class TR7Mrc(ProtocolTransition):
    def __init__(self): super().__init__('TR7_mrc')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase == F
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, phase=MRC)

PROTOCOL_TRANSITIONS = [
    TR1Initiate(),
    TR2Verify(),
    TR3aRecordAck(),
    TR3bCommit(),
    TR4RejectAbort(),
    TR5Expedited(),
    TR6Fallback(),
    TR7Mrc()
]
