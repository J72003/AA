import sqlite3

import pytest

from auditlens.db.migrate import (
    create_audit_reports_table,
    create_compliance_rules_table,
    create_eval_runs_table,
)


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    yield connection
    connection.close()


def _columns(conn, table_name):
    return {row[1]: row[2] for row in conn.execute(f"PRAGMA table_info({table_name})")}


def test_audit_reports_table_has_expected_columns_and_types(conn):
    create_audit_reports_table(conn)
    columns = _columns(conn, "audit_reports")
    assert columns == {
        "id": "INTEGER",
        "loan_id": "INTEGER",
        "risk_tier": "TEXT",
        "flags": "TEXT",
        "evidence": "TEXT",
        "agent_reasoning_summary": "TEXT",
        "created_at": "TIMESTAMP",
        "model_version": "TEXT",
        "eval_run_id": "TEXT",
    }


def test_audit_reports_enforces_not_null_on_required_fields(conn):
    create_audit_reports_table(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO audit_reports (loan_id, flags, evidence) VALUES (1, '[]', '[]')"
        )  # missing risk_tier


def test_compliance_rules_table_has_expected_columns_and_types(conn):
    create_compliance_rules_table(conn)
    columns = _columns(conn, "compliance_rules")
    assert columns == {
        "id": "INTEGER",
        "rule_name": "TEXT",
        "rule_description": "TEXT",
        "rule_logic": "TEXT",
        "severity": "TEXT",
    }


def test_eval_runs_table_has_expected_columns_and_types(conn):
    create_eval_runs_table(conn)
    columns = _columns(conn, "eval_runs")
    assert columns == {
        "id": "INTEGER",
        "run_id": "TEXT",
        "created_at": "TIMESTAMP",
        "model_version": "TEXT",
        "overall_passed": "INTEGER",
        "suite_results": "TEXT",
    }


def test_eval_runs_enforces_not_null_on_required_fields(conn):
    create_eval_runs_table(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO eval_runs (run_id, overall_passed) VALUES ('r1', 1)"
        )  # missing suite_results


def test_migrations_are_idempotent(conn):
    create_audit_reports_table(conn)
    create_audit_reports_table(conn)  # should not raise
    create_compliance_rules_table(conn)
    create_compliance_rules_table(conn)  # should not raise
    create_eval_runs_table(conn)
    create_eval_runs_table(conn)  # should not raise
