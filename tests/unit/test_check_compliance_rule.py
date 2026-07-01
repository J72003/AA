import sqlite3

import pytest

from auditlens.db.ingest import create_loans_table
from auditlens.db.seed_rules import seed_compliance_rules
from auditlens.tools.check_compliance_rule import RULE_EVALUATORS, check_compliance_rule


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    conn = sqlite3.connect(path)
    create_loans_table(conn)
    conn.executemany(
        """
        INSERT INTO loans (loan_id, loan_amnt, annual_inc, dti, grade, delinq_2yrs)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (1, 10000, 50000, 30.0, "B", 0),   # passes max_dti (30 <= 45)
            (2, 10000, 50000, 50.0, "B", 0),   # fails max_dti (50 > 45)
        ],
    )
    conn.commit()
    conn.close()
    seed_compliance_rules(db_path=path)
    return path


def _rule_id_for(db_path, rule_name):
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT id FROM compliance_rules WHERE rule_name = ?", (rule_name,)
    ).fetchone()
    conn.close()
    return row[0]


def test_check_compliance_rule_pass(db_path):
    rule_id = _rule_id_for(db_path, "max_dti")
    result = check_compliance_rule(1, rule_id, db_path=db_path)
    assert result["passed"] is True
    assert result["rule_name"] == "max_dti"
    assert "explanation" in result and result["explanation"]


def test_check_compliance_rule_fail(db_path):
    rule_id = _rule_id_for(db_path, "max_dti")
    result = check_compliance_rule(2, rule_id, db_path=db_path)
    assert result["passed"] is False
    assert "Failed" in result["explanation"]


def test_check_compliance_rule_invalid_loan_id(db_path):
    rule_id = _rule_id_for(db_path, "max_dti")
    result = check_compliance_rule(999, rule_id, db_path=db_path)
    assert result["error"] == "not_found"


def test_check_compliance_rule_invalid_rule_id(db_path):
    result = check_compliance_rule(1, 999999, db_path=db_path)
    assert result["error"] == "not_found"


@pytest.mark.parametrize(
    "rule_name, passing_loan, failing_loan",
    [
        (
            "min_annual_income",
            {"annual_inc": 30000},
            {"annual_inc": 10000},
        ),
        (
            "max_loan_to_income_ratio",
            {"loan_amnt": 10000, "annual_inc": 50000},
            {"loan_amnt": 45000, "annual_inc": 50000},
        ),
        (
            "income_verification_required_for_large_loans",
            {"loan_amnt": 30000, "verification_status": "Verified"},
            {"loan_amnt": 30000, "verification_status": "Not Verified"},
        ),
        (
            "no_recent_severe_delinquency_for_prime_grades",
            {"grade": "A", "delinq_2yrs": 0},
            {"grade": "A", "delinq_2yrs": 2},
        ),
        (
            "max_revolving_utilization",
            {"revol_util": 40.0},
            {"revol_util": 95.0},
        ),
        (
            "public_record_disclosure",
            {"pub_rec": 0},
            {"pub_rec": 3},
        ),
        (
            "interest_rate_ceiling",
            {"int_rate": 12.0},
            {"int_rate": 40.0},
        ),
    ],
)
def test_each_rule_evaluator_passes_and_fails_as_expected(rule_name, passing_loan, failing_loan):
    evaluator = RULE_EVALUATORS[rule_name]
    assert evaluator(passing_loan) is True
    assert evaluator(failing_loan) is False
