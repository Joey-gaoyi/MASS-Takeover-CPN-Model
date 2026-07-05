import os
import sys

# Add parent directory to path so we can import model
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collections import deque
from dataclasses import dataclass
from model import Marking, INITIAL_MARKING, Config, B0, B1, B2, B3, TRANSITIONS

# Section 9: Reachability graph construction

@dataclass
class Edge:
    source: Marking
    target: Marking
    transition_name: str
    kind: str

@dataclass
class ReachabilityGraph:
    config: Config
    markings: set[Marking]
    edges: list[Edge]

def build_reachability_graph(initial_marking: Marking, config: Config) -> ReachabilityGraph:
    """Builds the full reachability graph for a given configuration using BFS."""
    queue = deque([initial_marking])
    visited = {initial_marking}
    edges = []

    while queue:
        current_m = queue.popleft()

        # Enumerate transitions in a fixed order (TRANSITIONS is fixed in model)
        for transition in TRANSITIONS:
            if transition.enabled(current_m, config):
                next_m = transition.fire(current_m, config)
                
                # Record the edge
                edges.append(Edge(
                    source=current_m,
                    target=next_m,
                    transition_name=transition.name,
                    kind=transition.kind
                ))

                if next_m not in visited:
                    visited.add(next_m)
                    queue.append(next_m)

    return ReachabilityGraph(config=config, markings=visited, edges=edges)

def self_check():
    """Temporary self-check: prints counts for each configuration."""
    configs = {
        'B0': B0,
        'B1': B1,
        'B2': B2,
        'B3': B3
    }
    
    print("Reachability Graph Construction Results:")
    print("-" * 45)
    print(f"{'Config':<8} | {'Markings (Nodes)':<15} | {'Edges':<15}")
    print("-" * 45)
    
    graphs = {}
    for name, config in configs.items():
        graph = build_reachability_graph(INITIAL_MARKING, config)
        graphs[name] = graph
        print(f"{name:<8} | {len(graph.markings):<15} | {len(graph.edges):<15}")
        
    print("-" * 45)
    return graphs

if __name__ == '__main__':
    self_check()
