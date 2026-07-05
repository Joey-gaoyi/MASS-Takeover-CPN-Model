# Section 5: Helper predicates
from .marking import Marking
from .colors import *

def holders(m: Marking) -> int:
    return m.hold_as + m.hold_ro + m.hold_oc

def holder(m: Marking) -> str:
    if m.hold_as == 1: return AS
    if m.hold_ro == 1: return RO
    if m.hold_oc == 1: return OC
    return NONE_RCV

def as_valid(m: Marking) -> bool:
    return m.valid_as == 1

def ro_valid(m: Marking) -> bool:
    return m.valid_ro == 1 and m.comms == 1

def oc_valid(m: Marking) -> bool:
    return m.valid_oc == 1

def party_valid(m: Marking, X: str) -> bool:
    if X == AS: return as_valid(m)
    if X == RO: return ro_valid(m)
    if X == OC: return oc_valid(m)
    return False

def holder_valid(m: Marking) -> bool:
    h = holder(m)
    if h in PARTIES:
        return party_valid(m, h)
    return False

def switch_needed(m: Marking) -> bool:
    h = holder(m)
    return h in PARTIES and not holder_valid(m)

def candidate_order(source: str) -> list[str]:
    if source == AS: return [RO, OC]
    if source == RO: return [OC, AS]
    if source == OC: return [AS, RO]
    return []

def eligible(m: Marking, C: str, oc_active: bool) -> bool:
    return party_valid(m, C) and C != holder(m) and (C != OC or oc_active)

def preferred_receiver(m: Marking, oc_active: bool) -> str:
    h = holder(m)
    for C in candidate_order(h):
        if eligible(m, C, oc_active):
            return C
    return NONE_RCV

def no_receiver(m: Marking, oc_active: bool) -> bool:
    return preferred_receiver(m, oc_active) == NONE_RCV

def fallback_context(m: Marking) -> bool:
    return switch_needed(m) or (m.phase in {S1, S2} and not party_valid(m, m.receiver))

def fallback_covers(m: Marking, cover_comms_down: bool) -> bool:
    return True if cover_comms_down else (m.comms == 1)

def next_candidate(m: Marking, oc_active: bool) -> str:
    h = holder(m)
    order = candidate_order(h)
    if m.receiver in order:
        idx = order.index(m.receiver)
        for C in order[idx+1:]:
            if eligible(m, C, oc_active):
                return C
    return NONE_RCV

def next_candidate_exists(m: Marking, oc_active: bool) -> bool:
    return next_candidate(m, oc_active) != NONE_RCV
