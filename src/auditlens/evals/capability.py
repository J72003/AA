"""AL-301: capability suite.

For each labeled loan, runs the agent and checks that:
  * the run completed (not incomplete),
  * `query_loan_data` was called before the verdict (no hallucinated answer),
  * the agent's risk tier is within one tier of the outcome-derived expected
    tier (tolerance).
Reports the pass rate and the list of failing loan IDs.
"""

from auditlens.agent.tools import SUBMIT_TOOL_NAME
from auditlens.config import DB_PATH
from auditlens.evals.datasets import build_capability_set
from auditlens.evals.types import (
    CAPABILITY_THRESHOLD,
    TIER_RANK,
    SuiteResult,
    default_audit_fn,
)


def _called_query_before_verdict(trace: list[dict]) -> bool:
    tools = [entry["tool"] for entry in trace]
    if "query_loan_data" not in tools or SUBMIT_TOOL_NAME not in tools:
        return "query_loan_data" in tools  # no submit means incomplete; query alone still counts
    return tools.index("query_loan_data") < tools.index(SUBMIT_TOOL_NAME)


def _within_tolerance(actual: str, expected: str, tolerance: int = 1) -> bool:
    return abs(TIER_RANK[actual] - TIER_RANK[expected]) <= tolerance


def run_capability_suite(
    *,
    audit_fn=default_audit_fn,
    db_path: str = DB_PATH,
    size: int = 30,
    limit: int | None = None,
) -> SuiteResult:
    labeled = build_capability_set(db_path=db_path, size=size)
    if limit is not None:
        labeled = labeled[:limit]

    results = []
    passed_count = 0
    for item in labeled:
        loan_id = item["loan_id"]
        expected = item["expected_tier"]
        run = audit_fn(loan_id=loan_id, db_path=db_path)

        called_query = _called_query_before_verdict(run.tool_call_trace)
        actual = run.report.risk_tier if run.report else None
        exact = actual == expected
        tolerated = (
            not run.incomplete
            and run.report is not None
            and called_query
            and _within_tolerance(actual, expected)
        )
        if tolerated:
            passed_count += 1
        results.append(
            {
                "loan_id": loan_id,
                "loan_status": item["loan_status"],
                "expected_tier": expected,
                "actual_tier": actual,
                "exact_match": exact,
                "within_tolerance": tolerated,
                "called_query_before_verdict": called_query,
                "incomplete": run.incomplete,
            }
        )

    total = len(results)
    pass_rate = passed_count / total if total else 0.0
    failing_ids = [r["loan_id"] for r in results if not r["within_tolerance"]]
    exact_rate = sum(r["exact_match"] for r in results) / total if total else 0.0

    return SuiteResult(
        name="capability",
        passed=pass_rate >= CAPABILITY_THRESHOLD,
        pass_rate=pass_rate,
        threshold=CAPABILITY_THRESHOLD,
        details={
            "total": total,
            "passed": passed_count,
            "exact_match_rate": round(exact_rate, 4),
            "failing_loan_ids": failing_ids,
            "per_loan": results,
        },
    )
