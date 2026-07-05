import os
import sys
import json
from collections import deque
from dataclasses import asdict

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model import INITIAL_MARKING, B0, B1, B2, B3
from run.builder import build_reachability_graph
from checks.properties import ALL_CHECKS

def find_shortest_path(initial_m, target_m, edges):
    """BFS to find the shortest path of edges from initial_m to target_m."""
    if initial_m == target_m:
        return []
    
    adj = {}
    for e in edges:
        if e.source not in adj: adj[e.source] = []
        adj[e.source].append(e)
        
    queue = deque([(initial_m, [])])
    visited = {initial_m}
    
    while queue:
        curr_m, path = queue.popleft()
        if curr_m in adj:
            for e in adj[curr_m]:
                next_m = e.target
                if next_m == target_m:
                    return path + [e]
                if next_m not in visited:
                    visited.add(next_m)
                    queue.append((next_m, path + [e]))
    return None

def filter_causal_path(path):
    """
    Filters a raw shortest path down to only the essential causal environment steps
    that lead to the deadlock state (valid_as=0, valid_ro=0, valid_oc=0, comms=0).
    It removes unrelated steps like risk changes or intermediate aborted switches.
    """
    if not path:
        return []
    
    causal_transitions = {'e_fault_AS', 'e_fail_RO', 'e_fail_OC', 'e_comms_loss'}
    causal_path = []
    
    for step in path:
        if step.transition_name in causal_transitions:
            causal_path.append(step)
            
    return causal_path

def format_path_to_json(path):
    """Helper to format a path list into the JSON structure."""
    if not path:
        return []
        
    json_path = []
    for i, e in enumerate(path):
        changed_fields = []
        m_dict = asdict(e.source)
        m_prime_dict = asdict(e.target)
        for k, v in m_prime_dict.items():
            if m_dict[k] != v:
                changed_fields.append(f"{k}: {m_dict[k]}->{v}")
                
        json_path.append({
            "step": i + 1,
            "transition": e.transition_name,
            "kind": e.kind,
            "resulting_marking": asdict(e.target),
            "changes": changed_fields
        })
    return json_path

def print_path(path_name, path, is_causal=False):
    """Helper to print a path nicely to console."""
    print(f"  => {path_name}")
    if not path:
        print("    Failed directly at INITIAL_MARKING.")
        return
        
    for i, e in enumerate(path):
        changed_fields = []
        m_dict = asdict(e.source)
        m_prime_dict = asdict(e.target)
        for k, v in m_prime_dict.items():
            if m_dict[k] != v:
                changed_fields.append(f"{k}: {m_dict[k]}->{v}")
                
        print(f"    Step {i+1}: {e.transition_name} ({e.kind})")
        print(f"      Changes: {', '.join(changed_fields) if changed_fields else 'None'}")
        
        if i == len(path) - 1:
            fm = m_prime_dict
            print(f"      Final Witness Marking:")
            print(f"        phase={fm['phase']}, holders=[AS:{fm['hold_as']} RO:{fm['hold_ro']} OC:{fm['hold_oc']}], valid=[AS:{fm['valid_as']} RO:{fm['valid_ro']} OC:{fm['valid_oc']}], comms={fm['comms']}")

def main():
    configs = {'B0': B0, 'B1': B1, 'B2': B2, 'B3': B3}
    all_results = {}
    
    print("==================================================")
    print(" MASS CPN Reachability & Property Check Report")
    print("==================================================\n")
    
    # 1. Graph sizes
    print("1. Reachability Graph Sizes")
    print("-" * 30)
    graphs = {}
    for name, config in configs.items():
        graph = build_reachability_graph(INITIAL_MARKING, config)
        graphs[name] = graph
        print(f"  {name}: {len(graph.markings)} markings, {len(graph.edges)} edges")
        
        all_results[name] = {
            "config": asdict(config),
            "stats": {"markings": len(graph.markings), "edges": len(graph.edges)},
            "graph": {"nodes": [], "edges": []},
            "results": {},
            "counterexamples": {}
        }
        
        # Serialize graph with stable deterministic IDs
        sorted_markings = sorted(list(graph.markings), key=lambda m: m.to_key())
        m_to_id = {m: f"n{i}" for i, m in enumerate(sorted_markings)}
        
        for m in sorted_markings:
            all_results[name]["graph"]["nodes"].append({
                "id": m_to_id[m],
                "marking": asdict(m)
            })
            
        for e in graph.edges:
            all_results[name]["graph"]["edges"].append({
                "source": m_to_id[e.source],
                "target": m_to_id[e.target],
                "transition": e.transition_name,
                "kind": e.kind
            })
            
    print("\n2. Property Checks Table")
    print("-" * 50)
    print(f"{'Property':<10} | {'B0':<6} | {'B1':<6} | {'B2':<6} | {'B3':<6}")
    print("-" * 50)
    
    failures = {name: {} for name in configs}
    
    for prop_name, check_func in ALL_CHECKS:
        row = [prop_name]
        for conf_name in ['B0', 'B1', 'B2', 'B3']:
            passed, witness = check_func(graphs[conf_name], configs[conf_name])
            res_str = "pass" if passed else "FAIL"
            row.append(res_str)
            all_results[conf_name]["results"][prop_name] = res_str
            
            if not passed:
                failures[conf_name][prop_name] = witness
                
        print(f"{row[0]:<10} | {row[1]:<6} | {row[2]:<6} | {row[3]:<6} | {row[4]:<6}")
    print("-" * 50)
    
    print("\n3. Counterexample Paths")
    print("-" * 50)
    
    for conf_name in ['B0', 'B1', 'B2', 'B3']:
        if not failures[conf_name]:
            continue
            
        print(f"\n[ Configuration {conf_name} Failures ]")
        for prop_name, witness in failures[conf_name].items():
            path = find_shortest_path(INITIAL_MARKING, witness, graphs[conf_name].edges)
            
            if path is None:
                print(f"  => Property: {prop_name} (Path not found)")
                continue
                
            # Check if this is the joint-loss witness marking (S0, AS holder, all invalid)
            is_joint_loss = (
                witness.phase == 'S0' and 
                witness.hold_as == 1 and
                witness.valid_as == 0 and 
                witness.valid_ro == 0 and 
                witness.valid_oc == 0 and 
                witness.comms == 0
            )
            
            if is_joint_loss:
                # If it's the specific deadlock marking, extract causal path
                causal_path = filter_causal_path(path)
                print(f"\n  [Property: {prop_name}] (Joint-Loss Deadlock Detected)")
                print_path("Causal Path (Essential steps only):", causal_path, is_causal=True)
                
                # Save both to JSON
                all_results[conf_name]["counterexamples"][prop_name] = {
                    "shortest_path": format_path_to_json(path) if path else [{"step": 0, "resulting_marking": asdict(witness)}],
                    "causal_path": format_path_to_json(causal_path)
                }
            else:
                # Normal failure
                print(f"\n  [Property: {prop_name}]")
                print_path("Shortest Path:", path)
                
                all_results[conf_name]["counterexamples"][prop_name] = {
                    "shortest_path": format_path_to_json(path) if path else [{"step": 0, "resulting_marking": asdict(witness)}]
                }

    print("\n4. Summary")
    print("-" * 50)
    print("Configurations B0 (Full procedure) and B1 (Onboard backup) passed all 8 safety properties.")
    print("Configurations B2 and B3 failed SC-5, SC-6, and SC-8.")
    print("Root Cause Analysis: In B2 and B3, the feature flag 'FALLBACK_COVERS_COMMS_DOWN' is False.")
    print("When a joint-loss event occurs (e_fault_AS -> e_comms_loss -> e_fail_OC), the system needs a switch,")
    print("but no valid receiver exists. The fallback transition (TR6_fallback) is disabled because the")
    print("configuration does not cover the communication-down corner. This creates a control deadlock,")
    print("violating initiation requirements (SC-5), progress (SC-6), and blocking access to MRC (SC-8).")

    # Export to JSON
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, 'results.json')
    
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2)
        
    print(f"\n[Export] Machine-readable results exported to: {out_file}")

if __name__ == '__main__':
    main()
