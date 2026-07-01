"""AL-101: schema migrations for AuditLens-specific tables.

Creates `audit_reports` and `compliance_rules` (PRD section 4.1) alongside
the `loans` table (populated separately by `auditlens.db.ingest`).
"""

import sqlite3

from auditlens.db.ingest import create_loans_table


def create_audit_reports_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_id INTEGER NOT NULL,
            risk_tier TEXT NOT NULL,
            flags TEXT NOT NULL,
            evidence TEXT NOT NULL,
            agent_reasoning_summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            model_version TEXT,
            eval_run_id TEXT
        )
    """)


def create_compliance_rules_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS compliance_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rule_name TEXT NOT NULL,
            rule_description TEXT NOT NULL,
            rule_logic TEXT NOT NULL,
            severity TEXT NOT NULL
        )
    """)


def create_eval_runs_table(conn: sqlite3.Connection) -> None:
    """Persists per-run eval results (AL-304) so eval history is inspectable,
    not just a local log. `suite_results` holds the per-suite pass rates and
    details as JSON.
    """
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eval_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            model_version TEXT,
            overall_passed INTEGER NOT NULL,
            suite_results TEXT NOT NULL
        )
    """)


def run_migrations(db_path: str = "data/auditlens.db") -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_loans_table(conn)
        create_audit_reports_table(conn)
        create_compliance_rules_table(conn)
        create_eval_runs_table(conn)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    run_migrations()
    print("Migrations applied.")
