"""Live end-to-end test hitting the real Anthropic API.

Skipped by default — it costs tokens and needs a key. Run explicitly with:
    RUN_LIVE=1 pytest tests/live -v
It requires the seeded data DB (data/auditlens.db) to exist.
"""

import os

import pytest

from auditlens.agent.orchestrator import run_audit
from auditlens.agent.tools import SUBMIT_TOOL_NAME
from auditlens.config import ANTHROPIC_API_KEY

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE") != "1" or not ANTHROPIC_API_KEY,
    reason="Set RUN_LIVE=1 and ANTHROPIC_API_KEY to run the live end-to-end test.",
)


def test_live_audit_produces_valid_report():
    result = run_audit(1)

    assert result.incomplete is False, result.reason
    assert result.report is not None
    assert result.report.risk_tier in {"LOW", "MEDIUM", "HIGH"}

    # AL-201: at least one tool was called before the verdict.
    tools = [entry["tool"] for entry in result.tool_call_trace]
    assert "query_loan_data" in tools
    assert tools[-1] == SUBMIT_TOOL_NAME
    # query_loan_data must precede the final submission.
    assert tools.index("query_loan_data") < tools.index(SUBMIT_TOOL_NAME)
