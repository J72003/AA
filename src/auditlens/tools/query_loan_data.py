"""AL-102: query_loan_data tool.

Fetches a loan record by ID using parameterized SQL. Returns a plain dict
result (never raises for a missing/invalid ID) so the agent's tool-use loop
always gets a well-formed tool result to reason over.
"""

import sqlite3

from auditlens.config import DB_PATH

TOOL_SCHEMA = {
    "name": "query_loan_data",
    "description": "Fetch a loan record and related fields by loan ID.",
    "input_schema": {
        "type": "object",
        "properties": {
            "loan_id": {"type": "integer", "description": "The loan ID to look up."},
        },
        "required": ["loan_id"],
    },
}


def query_loan_data(loan_id: int, db_path: str = DB_PATH) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute("SELECT * FROM loans WHERE loan_id = ?", (loan_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        return {"error": "not_found", "message": f"No loan found with loan_id={loan_id}"}

    return dict(row)
