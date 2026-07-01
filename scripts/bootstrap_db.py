"""Idempotently build the AuditLens SQLite DB (for container/first-run startup).

Downloads the LendingClub CSV if missing, ingests it, applies migrations, and
seeds compliance rules. Safe to run repeatedly — skips ingestion if the loans
table is already populated.
"""

import sqlite3
import urllib.request
from pathlib import Path

from auditlens.config import DB_PATH
from auditlens.db.ingest import DEFAULT_CSV_PATH, ingest
from auditlens.db.migrate import run_migrations
from auditlens.db.seed_rules import seed_compliance_rules

CSV_URL = "https://www.openintro.org/data/csv/loans_full_schema.csv"


def _loans_populated(db_path: str) -> bool:
    if not Path(db_path).exists():
        return False
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='loans'"
        ).fetchone()
        if row is None:
            return False
        count = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    finally:
        conn.close()
    return count > 0


def bootstrap(db_path: str = DB_PATH) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    if not _loans_populated(db_path):
        if not DEFAULT_CSV_PATH.exists():
            DEFAULT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
            print(f"Downloading dataset from {CSV_URL} ...")
            urllib.request.urlretrieve(CSV_URL, DEFAULT_CSV_PATH)  # noqa: S310 (trusted URL)
        print("Ingesting loans ...")
        count = ingest(csv_path=DEFAULT_CSV_PATH, db_path=db_path)
        print(f"Ingested {count} loans.")
    else:
        print("Loans table already populated; skipping ingest.")

    run_migrations(db_path)
    inserted = seed_compliance_rules(db_path=db_path)
    print(f"Migrations applied; seeded {inserted} new compliance rules.")


if __name__ == "__main__":
    bootstrap()
