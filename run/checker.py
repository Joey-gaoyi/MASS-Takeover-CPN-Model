import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model import INITIAL_MARKING, B0, B1, B2, B3
from run.builder import build_reachability_graph
from checks.properties import ALL_CHECKS

def run_all_checks():
    configs = {
        'B0': B0,
        'B1': B1,
        'B2': B2,
        'B3': B3
    }
    
    # Pre-build graphs
    graphs = {}
    for name, config in configs.items():
        graphs[name] = build_reachability_graph(INITIAL_MARKING, config)
        
    print("Property Check Results:")
    print("-" * 50)
    print(f"{'Property':<10} | {'B0':<6} | {'B1':<6} | {'B2':<6} | {'B3':<6}")
    print("-" * 50)
    
    for prop_name, check_func in ALL_CHECKS:
        results = []
        for conf_name in ['B0', 'B1', 'B2', 'B3']:
            graph = graphs[conf_name]
            config = configs[conf_name]
            passed, _ = check_func(graph, config)
            results.append("pass" if passed else "FAIL")
            
        print(f"{prop_name:<10} | {results[0]:<6} | {results[1]:<6} | {results[2]:<6} | {results[3]:<6}")
        
    print("-" * 50)

if __name__ == '__main__':
    run_all_checks()
