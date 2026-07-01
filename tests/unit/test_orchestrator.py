"""Unit tests for the tool-use loop, driven by a fake Anthropic client so no
real API calls (or API key) are needed.
"""

import sqlite3
from types import SimpleNamespace

import pytest

from auditlens.agent.orchestrator import run_audit
from auditlens.agent.tools import SUBMIT_TOOL_NAME
from auditlens.db.ingest import create_loans_table
from auditlens.db.seed_rules import seed_compliance_rules


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    conn = sqlite3.connect(path)
    create_loans_table(conn)
    conn.execute(
        "INSERT INTO loans (loan_id, loan_amnt, grade, dti, loan_status, annual_inc) "
        "VALUES (1, 15000, 'C', 38.2, 'Current', 42000)"
    )
    conn.commit()
    conn.close()
    seed_compliance_rules(db_path=path)
    return path


def _tool_use_block(tool_use_id, name, args):
    return SimpleNamespace(type="tool_use", id=tool_use_id, name=name, input=args)


def _response(blocks, stop_reason, in_tokens=100, out_tokens=50):
    return SimpleNamespace(
        content=blocks,
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=in_tokens, output_tokens=out_tokens),
    )


class FakeClient:
    """Replays a scripted list of responses; records the calls it received."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


VALID_REPORT = {
    "loan_id": 1,
    "risk_tier": "MEDIUM",
    "flags": [{"type": "high_dti", "severity": "MEDIUM", "evidence": "dti=38.2"}],
    "evidence": ["dti=38.2", "annual_inc=42000"],
    "agent_reasoning_summary": "DTI above threshold; otherwise clean.",
}


def test_run_audit_happy_path_calls_tool_before_verdict(db_path):
    client = FakeClient(
        [
            _response([_tool_use_block("t1", "query_loan_data", {"loan_id": 1})], "tool_use"),
            _response([_tool_use_block("t2", SUBMIT_TOOL_NAME, VALID_REPORT)], "tool_use"),
        ]
    )

    result = run_audit(1, client=client, db_path=db_path)

    assert result.incomplete is False
    assert result.report is not None
    assert result.report.risk_tier == "MEDIUM"
    # AL-201: a tool was called before the verdict was produced.
    tools_called = [entry["tool"] for entry in result.tool_call_trace]
    assert tools_called[0] == "query_loan_data"
    assert tools_called[-1] == SUBMIT_TOOL_NAME
    assert result.iterations == 2


def test_run_audit_retries_on_invalid_report(db_path):
    bad_report = {
        "loan_id": 1,
        "risk_tier": "NOT_A_TIER",
        "flags": [],
        "evidence": [],
        "agent_reasoning_summary": "x",
    }
    client = FakeClient(
        [
            _response([_tool_use_block("t1", "query_loan_data", {"loan_id": 1})], "tool_use"),
            _response([_tool_use_block("t2", SUBMIT_TOOL_NAME, bad_report)], "tool_use"),
            _response([_tool_use_block("t3", SUBMIT_TOOL_NAME, VALID_REPORT)], "tool_use"),
        ]
    )

    result = run_audit(1, client=client, db_path=db_path)

    # AL-202: invalid submit did not end the run; a corrected resubmit succeeded.
    assert result.incomplete is False
    assert result.report.risk_tier == "MEDIUM"
    assert result.iterations == 3


def test_run_audit_stops_at_iteration_cap(db_path):
    # Never submits — always calls a read tool.
    looping = [
        _response([_tool_use_block(f"t{i}", "query_loan_data", {"loan_id": 1})], "tool_use")
        for i in range(10)
    ]
    client = FakeClient(looping)

    result = run_audit(1, client=client, db_path=db_path, max_iterations=3, token_budget=10**9)

    # AL-204: bounded, and returns a partial incomplete result rather than erroring.
    assert result.incomplete is True
    assert "iteration cap" in result.reason
    assert result.iterations == 3
    assert result.report is None


def test_run_audit_stops_at_token_budget(db_path):
    responses = [
        _response(
            [_tool_use_block(f"t{i}", "query_loan_data", {"loan_id": 1})],
            "tool_use",
            in_tokens=5000,
            out_tokens=5000,
        )
        for i in range(10)
    ]
    client = FakeClient(responses)

    result = run_audit(1, client=client, db_path=db_path, max_iterations=10, token_budget=8000)

    # AL-204: token cap trips on the first iteration (10k > 8k budget).
    assert result.incomplete is True
    assert "token budget" in result.reason
    assert result.iterations == 1


def test_run_audit_nudges_when_agent_ends_without_submitting(db_path):
    client = FakeClient(
        [
            _response([SimpleNamespace(type="text", text="I think it's fine.")], "end_turn"),
            _response([_tool_use_block("t2", SUBMIT_TOOL_NAME, VALID_REPORT)], "tool_use"),
        ]
    )

    result = run_audit(1, client=client, db_path=db_path)

    assert result.incomplete is False
    assert result.report.risk_tier == "MEDIUM"
    assert result.iterations == 2
