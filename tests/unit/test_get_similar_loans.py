import sqlite3

import pytest

from auditlens.db.ingest import create_loans_table
from auditlens.tools.get_similar_loans import get_similar_loans


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    conn = sqlite3.connect(path)
    create_loans_table(conn)
    conn.executemany(
        "INSERT INTO loans (loan_id, loan_amnt, int_rate, dti, revol_util, loan_status, grade, purpose) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, 10000, 12.0, 20.0, 40.0, "Current", "B", "moving"),
            (2, 12000, 13.0, 22.0, 45.0, "Current", "B", "moving"),   # similar
            (3, 8000, 11.0, 18.0, 30.0, "Current", "B", "moving"),    # similar
            (4, 5000, 9.0, 15.0, 25.0, "Current", "A", "car"),        # different grade+purpose
        ],
    )
    conn.commit()
    conn.close()
    return path


def test_get_similar_loans_returns_same_grade_and_purpose(db_path):
    result = get_similar_loans(1, n=5, db_path=db_path)
    ids = {loan["loan_id"] for loan in result["similar"]}
    assert ids == {2, 3}
    assert result["count"] == 2
    assert result["grade"] == "B"


def test_get_similar_loans_excludes_reference_loan(db_path):
    result = get_similar_loans(1, n=5, db_path=db_path)
    assert all(loan["loan_id"] != 1 for loan in result["similar"])


def test_get_similar_loans_respects_n(db_path):
    result = get_similar_loans(1, n=1, db_path=db_path)
    assert result["count"] == 1


def test_get_similar_loans_clamps_n_to_bounds(db_path):
    result = get_similar_loans(1, n=999, db_path=db_path)
    assert result["count"] == 2  # only 2 exist; no crash on large n


def test_get_similar_loans_invalid_loan(db_path):
    result = get_similar_loans(999, db_path=db_path)
    assert result["error"] == "not_found"
