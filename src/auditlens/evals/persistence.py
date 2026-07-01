"""AL-304 (data layer): persist eval runs and query the latest.

Eval results are written to the `eval_runs` table so history is inspectable,
not just a console log. The HTTP `/evals/latest` endpoint (Epic 4) reads
through `get_latest_eval_run`.
"""

import json
import sqlite3

from auditlens.config import DB_PATH
from auditlens.db.migrate import create_eval_runs_table


def save_eval_run(
    run_id: str,
    model_version: str,
    overall_passed: bool,
    suite_results: list[dict],
    db_path: str = DB_PATH,
) -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_eval_runs_table(conn)
        conn.execute(
            "INSERT INTO eval_runs (run_id, model_version, overall_passed, suite_results) "
            "VALUES (?, ?, ?, ?)",
            (run_id, model_version, int(overall_passed), json.dumps(suite_results)),
        )
        conn.commit()
    finally:
        conn.close()


def get_latest_eval_run(db_path: str = DB_PATH) -> dict | None:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        create_eval_runs_table(conn)
        row = conn.execute(
            "SELECT run_id, created_at, model_version, overall_passed, suite_results "
            "FROM eval_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None
    return {
        "run_id": row["run_id"],
        "created_at": row["created_at"],
        "model_version": row["model_version"],
        "overall_passed": bool(row["overall_passed"]),
        "suites": json.loads(row["suite_results"]),
    }
