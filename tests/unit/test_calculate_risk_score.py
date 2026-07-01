import sqlite3

import pytest

from auditlens.db.ingest import create_loans_table
from auditlens.tools.calculate_risk_score import (
    _dti_points,
    _loan_to_income_points,
    _revol_util_points,
    _status_points,
    calculate_risk_score,
)


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    conn = sqlite3.connect(path)
    create_loans_table(conn)
    conn.executemany(
        """
        INSERT INTO loans (
            loan_id, loan_amnt, grade, dti, delinq_2yrs, pub_rec,
            revol_util, loan_status, annual_inc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            # clean, low-risk loan
            (1, 5000, "A", 10.0, 0, 0, 20.0, "Current", 100000),
            # high DTI, high utilization, charged off
            (2, 15000, "D", 45.0, 2, 1, 95.0, "Charged Off", 42000),
            # moderate risk
            (3, 8000, "D", 38.0, 0, 0, 75.0, "Current", 50000),
        ],
    )
    conn.commit()
    conn.close()
    return path


def test_calculate_risk_score_is_deterministic(db_path):
    first = calculate_risk_score(2, db_path=db_path)
    second = calculate_risk_score(2, db_path=db_path)
    assert first == second


def test_calculate_risk_score_low_risk_loan(db_path):
    result = calculate_risk_score(1, db_path=db_path)
    assert result["tier"] == "LOW"


def test_calculate_risk_score_high_risk_loan(db_path):
    result = calculate_risk_score(2, db_path=db_path)
    assert result["tier"] == "HIGH"


def test_calculate_risk_score_moderate_risk_loan(db_path):
    result = calculate_risk_score(3, db_path=db_path)
    assert result["tier"] == "MEDIUM"


def test_calculate_risk_score_returns_not_found_for_invalid_loan(db_path):
    result = calculate_risk_score(999, db_path=db_path)
    assert result["error"] == "not_found"


def test_calculate_risk_score_repeated_runs_agree_across_all_fixture_loans(db_path):
    for loan_id in (1, 2, 3):
        runs = [calculate_risk_score(loan_id, db_path=db_path) for _ in range(5)]
        assert all(r == runs[0] for r in runs)


@pytest.mark.parametrize(
    "dti, expected",
    [(None, 0), (10.0, 0), (30.0, 10), (37.0, 20), (41.0, 30)],
)
def test_dti_points_thresholds(dti, expected):
    assert _dti_points(dti) == expected


@pytest.mark.parametrize(
    "revol_util, expected",
    [(None, 0), (30.0, 0), (60.0, 5), (80.0, 10), (95.0, 15)],
)
def test_revol_util_points_thresholds(revol_util, expected):
    assert _revol_util_points(revol_util) == expected


@pytest.mark.parametrize(
    "status, expected",
    [(None, 0), ("Current", 0), ("Late (31-120 days)", 25), ("Charged Off", 40), ("Default", 40)],
)
def test_status_points(status, expected):
    assert _status_points(status) == expected


@pytest.mark.parametrize(
    "loan_amnt, annual_inc, expected",
    [(None, 50000, 0), (10000, None, 0), (10000, 50000, 0), (30000, 50000, 10)],
)
def test_loan_to_income_points(loan_amnt, annual_inc, expected):
    assert _loan_to_income_points(loan_amnt, annual_inc) == expected
