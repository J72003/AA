"""get_similar_loans tool (PRD section 5).

Retrieves comparable loans (same grade and purpose) to give the agent context
for judging whether a loan's terms are typical or anomalous.
"""

import sqlite3

from auditlens.config import DB_PATH
from auditlens.tools.query_loan_data import query_loan_data

TOOL_SCHEMA = {
    "name": "get_similar_loans",
    "description": (
        "Retrieve comparable loans (same grade and purpose) for context when "
        "judging whether a loan's terms look typical or anomalous."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "loan_id": {"type": "integer", "description": "The reference loan ID."},
            "n": {
                "type": "integer",
                "description": "Number of comparable loans to return (1-20).",
            },
        },
        "required": ["loan_id"],
    },
}

SUMMARY_COLUMNS = ["loan_id", "loan_amnt", "int_rate", "dti", "revol_util", "loan_status"]


def get_similar_loans(loan_id: int, n: int = 5, db_path: str = DB_PATH) -> dict:
    loan = query_loan_data(loan_id, db_path=db_path)
    if "error" in loan:
        return loan

    n = max(1, min(20, n))
    columns = ", ".join(SUMMARY_COLUMNS)  # from the module-level constant, not user input
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"SELECT {columns} FROM loans "  # noqa: S608
            "WHERE grade IS ? AND purpose IS ? AND loan_id != ? "
            "ORDER BY loan_id LIMIT ?",
            (loan.get("grade"), loan.get("purpose"), loan_id, n),
        ).fetchall()
    finally:
        conn.close()

    return {
        "loan_id": loan_id,
        "grade": loan.get("grade"),
        "purpose": loan.get("purpose"),
        "count": len(rows),
        "similar": [dict(row) for row in rows],
    }
