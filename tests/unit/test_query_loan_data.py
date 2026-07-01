import sqlite3

import pytest

from auditlens.db.ingest import create_loans_table
from auditlens.tools.query_loan_data import query_loan_data


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    conn = sqlite3.connect(path)
    create_loans_table(conn)
    conn.execute(
        "INSERT INTO loans (loan_id, loan_amnt, grade, dti, loan_status) "
        "VALUES (1, 15000, 'B', 38.2, 'Current')"
    )
    conn.commit()
    conn.close()
    return path


def test_query_loan_data_returns_record_for_valid_id(db_path):
    result = query_loan_data(1, db_path=db_path)
    assert result["loan_id"] == 1
    assert result["loan_amnt"] == 15000
    assert result["grade"] == "B"
    assert result["dti"] == 38.2
    assert "error" not in result


def test_query_loan_data_returns_not_found_for_invalid_id(db_path):
    result = query_loan_data(999999, db_path=db_path)
    assert result == {
        "error": "not_found",
        "message": "No loan found with loan_id=999999",
    }


def test_query_loan_data_does_not_raise_on_missing_id(db_path):
    # Should return an error dict, not propagate an exception.
    result = query_loan_data(-1, db_path=db_path)
    assert result["error"] == "not_found"
