"""Independent standard-library reference for the textbook's 0/1 knapsack."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def optimum(rows, capacity):
    # Each layer uses the previous layer, so an item can be chosen at most once.
    previous = [0] * (capacity + 1)
    for row in rows:
        weight, value = int(row['weight']), int(row['value'])
        current = previous.copy()
        for available in range(weight, capacity + 1):
            current[available] = max(previous[available], previous[available-weight] + value)
        previous = current
    return previous[capacity]


def evaluate(path):
    raw = path.read_bytes()
    with path.open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    cases = [{'capacity': c, 'dynamic_programming_optimum': optimum(rows, c)} for c in (12, 15)]
    # This is the chromosome printed in the existing manuscript, not a new GA run.
    bits = [1, 1, 0, 1, 0, 0, 1, 1]
    assert len(rows) == len(bits) == 8
    weight = sum(bit * int(row['weight']) for bit, row in zip(bits, rows))
    value = sum(bit * int(row['value']) for bit, row in zip(bits, rows))
    assert [x['dynamic_programming_optimum'] for x in cases] == [31, 38]
    assert weight == 15 and value == 38
    return {'input_sha256': hashlib.sha256(raw).hexdigest(), 'item_count': len(rows),
            'cases': cases, 'printed_chromosome': {'bits': bits, 'weight': weight, 'value': value,
            'feasible_at_capacity_15': weight <= 15, 'matches_dp_optimum': value == optimum(rows, 15)},
            'new_ga_execution': False, 'scope': 'two capacities and one printed chromosome; not GA convergence or seed robustness'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('csv_path', type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.csv_path), indent=2))
