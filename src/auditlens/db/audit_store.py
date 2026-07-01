"""Persistence for agent audit reports (backs POST /audit and
GET /audit/{loan_id}/history).

`flags` and `evidence` are stored as JSON text in the `audit_reports` table
(created by AL-101).
"""

import json
import sqlite3

from auditlens.agent.schemas import AuditReport
from auditlens.config import DB_PATH
from auditlens.db.migrate import create_audit_reports_table


def save_audit_report(
    report: AuditReport,
    model_version: str,
    db_path: str = DB_PATH,
    eval_run_id: str | None = None,
) -> int:
    conn = sqlite3.connect(db_path)
    try:
        create_audit_reports_table(conn)
        cursor = conn.execute(
            "INSERT INTO audit_reports "
            "(loan_id, risk_tier, flags, evidence, agent_reasoning_summary, model_version, eval_run_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                report.loan_id,
                report.risk_tier,
                json.dumps([f.model_dump() for f in report.flags]),
                json.dumps(report.evidence),
                report.agent_reasoning_summary,
                model_version,
                eval_run_id,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_audit_history(loan_id: int, db_path: str = DB_PATH) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        create_audit_reports_table(conn)
        rows = conn.execute(
            "SELECT id, loan_id, risk_tier, flags, evidence, agent_reasoning_summary, "
            "created_at, model_version, eval_run_id "
            "FROM audit_reports WHERE loan_id = ? ORDER BY id DESC",
            (loan_id,),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "id": row["id"],
            "loan_id": row["loan_id"],
            "risk_tier": row["risk_tier"],
            "flags": json.loads(row["flags"]),
            "evidence": json.loads(row["evidence"]),
            "agent_reasoning_summary": row["agent_reasoning_summary"],
            "created_at": row["created_at"],
            "model_version": row["model_version"],
            "eval_run_id": row["eval_run_id"],
        }
        for row in rows
    ]
