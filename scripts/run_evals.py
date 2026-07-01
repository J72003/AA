"""Run the eval harness and print a pass/fail report (Sprint 3 goal: `make eval`).

Usage:
    python scripts/run_evals.py [--capability-limit N] [--consistency-n N] [--no-persist]

By default runs the full suites against the real API. Use --capability-limit
and --consistency-n to run a smaller, cheaper subset (e.g. for a quick demo).
"""

import argparse
import json
import sys

from auditlens.config import ANTHROPIC_API_KEY
from auditlens.evals.runner import run_all_suites
from auditlens.logging_config import configure_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the AuditLens eval harness.")
    parser.add_argument("--capability-size", type=int, default=30)
    parser.add_argument(
        "--capability-limit",
        type=int,
        default=None,
        help="Cap how many capability loans actually run (cost control).",
    )
    parser.add_argument("--consistency-n", type=int, default=5)
    parser.add_argument("--no-persist", action="store_true")
    parser.add_argument("--log-level", default="WARNING")
    args = parser.parse_args()

    configure_logging(args.log_level)

    if not ANTHROPIC_API_KEY:
        print("ANTHROPIC_API_KEY is not set.", file=sys.stderr)
        return 2

    report = run_all_suites(
        capability_size=args.capability_size,
        capability_limit=args.capability_limit,
        consistency_n=args.consistency_n,
        persist=not args.no_persist,
    )

    print(json.dumps(report.to_dict(), indent=2))
    print("\n=== Eval Summary ===")
    for suite in report.suites:
        status = "PASS" if suite.passed else "FAIL"
        print(
            f"  [{status}] {suite.name:12s} {suite.pass_rate:6.1%} (threshold {suite.threshold:.0%})"
        )
    overall = "PASS" if report.overall_passed else "FAIL"
    print(f"  ---- OVERALL: {overall} ----")

    return 0 if report.overall_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
