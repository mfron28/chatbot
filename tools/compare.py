"""Compare the latest run with the baseline and report regressions.

Run:   python tools/compare.py
       python tools/compare.py --threshold 10
Exit codes:
  0 = OK (pass rate did not drop by more than the threshold)
  1 = regression (pass rate dropped by more than the threshold)
  2 = a results file is missing

Save a new baseline (after a run you are happy with):
       cp results/latest.json results/baseline.json
"""

import argparse
import json
import sys
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
DEFAULT_THRESHOLD = 5.0  # percentage points


def load_statuses(path: Path) -> dict:
    """Return {case id: "pass" or "fail"} from a results file."""
    if not path.exists():
        print(f"File not found: {path}")
        sys.exit(2)
    with open(path, encoding="utf-8") as file:
        report = json.load(file)
    return {result["id"]: result["status"] for result in report["results"]}


def pass_rate(statuses: dict, case_ids: set) -> float:
    """Percentage of the given cases that passed (0 to 100)."""
    if not case_ids:
        return 0.0
    passed = sum(1 for case_id in case_ids if statuses[case_id] == "pass")
    return 100 * passed / len(case_ids)


def print_list(title: str, case_ids: list) -> None:
    print(f"\n{title} ({len(case_ids)}):")
    for case_id in case_ids:
        print(f"  - {case_id}")
    if not case_ids:
        print("  (none)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", type=Path, default=RESULTS_DIR / "baseline.json")
    parser.add_argument("--latest", type=Path, default=RESULTS_DIR / "latest.json")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help=f"max allowed pass-rate drop in percentage points (default {DEFAULT_THRESHOLD})",
    )
    args = parser.parse_args()

    baseline = load_statuses(args.baseline)
    latest = load_statuses(args.latest)

    # Only compare cases that exist in both runs, so a partial run
    # (pytest -k ...) or newly added cases do not distort the pass rate.
    common = set(baseline) & set(latest)
    regressions = sorted(i for i in common if baseline[i] == "pass" and latest[i] == "fail")
    fixes = sorted(i for i in common if baseline[i] == "fail" and latest[i] == "pass")
    new_cases = sorted(set(latest) - set(baseline))
    missing_cases = sorted(set(baseline) - set(latest))

    print_list("REGRESSIONS: pass -> fail", regressions)
    print_list("FIXES: fail -> pass", fixes)
    if new_cases:
        print_list("New cases (not in baseline, not compared)", new_cases)
    if missing_cases:
        print_list("Missing cases (in baseline, not in latest run)", missing_cases)

    baseline_rate = pass_rate(baseline, common)
    latest_rate = pass_rate(latest, common)
    drop = baseline_rate - latest_rate

    print(f"\nCompared cases: {len(common)}")
    print(f"Baseline pass rate: {baseline_rate:.1f}%")
    print(f"Latest pass rate:   {latest_rate:.1f}%")
    print(f"Change:             {-drop:+.1f} points (allowed drop: {args.threshold:.1f})")

    if drop > args.threshold:
        print("\nRESULT: REGRESSION. Pass rate dropped more than the threshold.")
        sys.exit(1)
    print("\nRESULT: OK")


if __name__ == "__main__":
    main()
