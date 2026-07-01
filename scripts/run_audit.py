"""Command-line runner for a single audit (Sprint 2 goal).

Usage:
    python scripts/run_audit.py <loan_id>

Runs the full agent loop end-to-end against the real Anthropic API and prints
the structured audit report (or an incomplete result) as JSON.
"""

import argparse
import json
import sys

from auditlens.agent.orchestrator import run_audit
from auditlens.config import ANTHROPIC_API_KEY
from auditlens.logging_config import configure_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an AuditLens audit on one loan.")
    parser.add_argument("loan_id", type=int, help="The loan ID to audit.")
    parser.add_argument("--log-level", default="INFO", help="Logging level (default: INFO).")
    args = parser.parse_args()

    configure_logging(args.log_level)

    if not ANTHROPIC_API_KEY:
        print(
            "ANTHROPIC_API_KEY is not set. Add it to a .env file or the environment.",
            file=sys.stderr,
        )
        return 2

    result = run_audit(args.loan_id)

    output = {
        "loan_id": result.loan_id,
        "incomplete": result.incomplete,
        "model_version": result.model_version,
        "iterations": result.iterations,
        "total_tokens": result.total_tokens,
        "reason": result.reason,
        "report": result.report.model_dump() if result.report else None,
        "tool_call_trace": result.tool_call_trace,
    }
    print(json.dumps(output, indent=2, default=str))
    return 0 if not result.incomplete else 1


if __name__ == "__main__":
    raise SystemExit(main())
