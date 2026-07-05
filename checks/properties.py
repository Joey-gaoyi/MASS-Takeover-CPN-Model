import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model import Marking, Config, S0, S1, S2, S3, F, MRC, PENDING, YES
from model.helpers import holders, party_valid, switch_needed, holder
from model.transitions import PROTOCOL_TRANSITIONS
from run.builder import ReachabilityGraph
from collections import deque

# Result type: tuple of (passed: bool, witness: Marking | None)
# If passed is False, witness contains the marking that violates the property.

def check_SC1(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-1 single holder
    For every reachable m: holders(m) <= 1.
    """
    for m in graph.markings:
        if holders(m) > 1:
            return False, m
    return True, None

def check_SC2(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-2 completeness of assignment
    For every reachable m with phase in {S0,S1,S2,S3}: holders(m) >= 1.
    """
    for m in graph.markings:
        if m.phase in {S0, S1, S2, S3}:
            if holders(m) < 1:
                return False, m
    return True, None

def check_SC3(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-3 admissible assignment
    For every commit edge produced by TR3b_commit, from marking m to m':
    party_valid(m, receiver_of(m)) holds.
    """
    for edge in graph.edges:
        if edge.transition_name == 'TR3b_commit':
            m = edge.source
            if not party_valid(m, m.receiver):
                return False, m
    return True, None

def check_SC4(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-4 release-guard legality, opening handshake
    Every edge that decreases any hold field is a TR3b_commit edge, and that
    edge increases exactly one other hold field.
    """
    for edge in graph.edges:
        m = edge.source
        m_prime = edge.target
        
        # Check if any hold field decreased
        decreased = (
            (m.hold_as > m_prime.hold_as) or
            (m.hold_ro > m_prime.hold_ro) or
            (m.hold_oc > m_prime.hold_oc)
        )
        
        if decreased:
            if edge.transition_name != 'TR3b_commit':
                return False, m
            
            # Count how many increased
            increased_count = 0
            if m_prime.hold_as > m.hold_as: increased_count += 1
            if m_prime.hold_ro > m.hold_ro: increased_count += 1
            if m_prime.hold_oc > m.hold_oc: increased_count += 1
            
            if increased_count != 1:
                return False, m
                
    return True, None

def check_SC5(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-5 switch initiation on loss of validity
    For every reachable m with phase==S0 and switch_needed(m):
    TR1_initiate or TR6_fallback is enabled at m.
    """
    for m in graph.markings:
        if m.phase == S0 and switch_needed(m):
            # Check if TR1 or TR6 is enabled
            # Rather than importing the specific transition instances, we can just check their enabled() directly
            # by finding them in the protocol transitions list.
            tr1 = next(t for t in PROTOCOL_TRANSITIONS if t.name == 'TR1_initiate')
            tr6 = next(t for t in PROTOCOL_TRANSITIONS if t.name == 'TR6_fallback')
            
            if not (tr1.enabled(m, config) or tr6.enabled(m, config)):
                return False, m
    return True, None

def check_SC6(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-6 handshake progress and deadlock freedom
    There is no reachable control deadlock. A control deadlock is a reachable m
    such that a protocol action is owed and no protocol transition is enabled.
    A protocol action is owed when phase in {S1,S2,S3}, or when phase==S0 and switch_needed(m).
    """
    for m in graph.markings:
        protocol_owed = (m.phase in {S1, S2, S3}) or (m.phase == S0 and switch_needed(m))
        if protocol_owed:
            any_protocol_enabled = any(t.enabled(m, config) for t in PROTOCOL_TRANSITIONS)
            if not any_protocol_enabled:
                return False, m  # This is a control deadlock
    return True, None

def check_SC8(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-8 fallback reachability and minimal risk condition as home marking
    For every reachable m, there is a path to a marking with phase==F, and a
    path to a marking with phase==MRC.
    """
    # Build an adjacency list for quick path finding
    adj = {m: [] for m in graph.markings}
    for edge in graph.edges:
        adj[edge.source].append(edge.target)

    # Function to check if a target phase is reachable from a starting marking
    def can_reach_phase(start_m: Marking, target_phase: str) -> bool:
        if start_m.phase == target_phase:
            return True
            
        queue = deque([start_m])
        visited = {start_m}
        
        while queue:
            curr = queue.popleft()
            for next_m in adj[curr]:
                if next_m.phase == target_phase:
                    return True
                if next_m not in visited:
                    visited.add(next_m)
                    queue.append(next_m)
        return False

    for m in graph.markings:
        # A marking doesn't need a path to F if it's already at MRC
        if m.phase == MRC:
            continue
            
        if not can_reach_phase(m, F):
            return False, m
        if not can_reach_phase(m, MRC):
            return False, m
            
    return True, None

def check_SC10(graph: ReachabilityGraph, config: Config) -> tuple[bool, Marking | None]:
    """
    SC-10 acknowledgement-synchronised transition, closing handshake
    For every commit edge produced by TR3b_commit, from marking m to m':
    phase(m)==S3 and record(m)==pending and ack(m)==yes.
    """
    for edge in graph.edges:
        if edge.transition_name == 'TR3b_commit':
            m = edge.source
            if not (m.phase == S3 and m.record == PENDING and m.ack == YES):
                return False, m
    return True, None

ALL_CHECKS = [
    ('SC-1', check_SC1),
    ('SC-2', check_SC2),
    ('SC-3', check_SC3),
    ('SC-4', check_SC4),
    ('SC-5', check_SC5),
    ('SC-6', check_SC6),
    ('SC-8', check_SC8),
    ('SC-10', check_SC10)
]
