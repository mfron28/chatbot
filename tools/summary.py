"""Print pass rates per category from results/latest.json.

Run:  python tools/summary.py
"""

import json
import sys
from pathlib import Path

RESULTS_PATH = Path(__file__).resolve().parent.parent / "results" / "latest.json"


def main() -> None:
    if not RESULTS_PATH.exists():
        print(f"No results found at {RESULTS_PATH}. Run pytest first.")
        sys.exit(1)

    with open(RESULTS_PATH, encoding="utf-8") as file:
        report = json.load(file)
    results = report["results"]

    # Count passed and total cases for each category, e.g. {"tone": [1, 2]}.
    counts = {}
    for result in results:
        passed_total = counts.setdefault(result["category"], [0, 0])
        if result["status"] == "pass":
            passed_total[0] += 1
        passed_total[1] += 1

    print(f"Run at: {report['run_at']}   Model: {report['model']}\n")
    print(f"{'Category':<15} {'Passed':>6} {'Total':>6} {'Rate':>7}")
    print("-" * 37)
    for category, (passed, total) in sorted(counts.items()):
        print(f"{category:<15} {passed:>6} {total:>6} {passed / total:>7.0%}")
    print("-" * 37)

    passed_all = sum(passed for passed, _ in counts.values())
    total_all = len(results)
    rate_all = passed_all / total_all if total_all else 0
    print(f"{'OVERALL':<15} {passed_all:>6} {total_all:>6} {rate_all:>7.0%}")

    failed = [result["id"] for result in results if result["status"] == "fail"]
    if failed:
        print("\nFailed cases:")
        for case_id in failed:
            print(f"  - {case_id}")


if __name__ == "__main__":
    main()
