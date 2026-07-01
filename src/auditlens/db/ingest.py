"""Loads the OpenIntro LendingClub `loans_full_schema` CSV into the AuditLens
SQLite `loans` table, mapping source columns onto the PRD's LendingClub field
names.

Source: https://www.openintro.org/data/csv/loans_full_schema.csv (10,000 real
LendingClub loan records, publicly downloadable without authentication). This
substitutes for the full 887K-record Kaggle dataset referenced in the PRD,
which requires Kaggle API credentials not available in this environment.

Fields with no equivalent in the source data (funded_amnt, revol_bal,
inq_last_6mths, last_pymnt_d) are approximated or left NULL — see
docs/data-notes.md for the full mapping and caveats.
"""

import csv
import sqlite3
from pathlib import Path

DEFAULT_CSV_PATH = Path("data/loans_full_schema.csv")


def _to_float(value: str) -> float | None:
    if value in ("", "NA", None):
        return None
    return float(value)


def _to_int(value: str) -> int | None:
    f = _to_float(value)
    return int(f) if f is not None else None


def transform_row(row: dict, loan_id: int) -> dict:
    total_credit_limit = _to_float(row["total_credit_limit"])
    total_credit_utilized = _to_float(row["total_credit_utilized"])
    revol_util = (
        round(100 * total_credit_utilized / total_credit_limit, 2)
        if total_credit_limit and total_credit_utilized is not None
        else None
    )
    loan_amnt = _to_float(row["loan_amount"])
    return {
        "loan_id": loan_id,
        "loan_amnt": loan_amnt,
        "funded_amnt": loan_amnt,  # not present in source; loans in this set are fully funded
        "term": _to_int(row["term"]),
        "int_rate": _to_float(row["interest_rate"]),
        "installment": _to_float(row["installment"]),
        "grade": row["grade"] or None,
        "sub_grade": row["sub_grade"] or None,
        "emp_length": _to_float(row["emp_length"]),
        "home_ownership": row["homeownership"] or None,
        "annual_inc": _to_float(row["annual_income"]),
        "verification_status": row["verified_income"] or None,
        "loan_status": row["loan_status"] or None,
        "purpose": row["loan_purpose"] or None,
        "dti": _to_float(row["debt_to_income"]),
        "delinq_2yrs": _to_int(row["delinq_2y"]),
        "inq_last_6mths": None,  # source only has inquiries_last_12m
        "open_acc": _to_int(row["open_credit_lines"]),
        "pub_rec": _to_int(row["public_record_bankrupt"]),
        "revol_bal": total_credit_utilized,  # closest available proxy
        "revol_util": revol_util,
        "total_pymnt": _to_float(row["paid_total"]),
        "total_rec_prncp": _to_float(row["paid_principal"]),
        "total_rec_int": _to_float(row["paid_interest"]),
        "last_pymnt_d": None,  # not present in source
    }


LOANS_COLUMNS = [
    "loan_id",
    "loan_amnt",
    "funded_amnt",
    "term",
    "int_rate",
    "installment",
    "grade",
    "sub_grade",
    "emp_length",
    "home_ownership",
    "annual_inc",
    "verification_status",
    "loan_status",
    "purpose",
    "dti",
    "delinq_2yrs",
    "inq_last_6mths",
    "open_acc",
    "pub_rec",
    "revol_bal",
    "revol_util",
    "total_pymnt",
    "total_rec_prncp",
    "total_rec_int",
    "last_pymnt_d",
]


def create_loans_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            loan_id INTEGER PRIMARY KEY,
            loan_amnt REAL,
            funded_amnt REAL,
            term INTEGER,
            int_rate REAL,
            installment REAL,
            grade TEXT,
            sub_grade TEXT,
            emp_length REAL,
            home_ownership TEXT,
            annual_inc REAL,
            verification_status TEXT,
            loan_status TEXT,
            purpose TEXT,
            dti REAL,
            delinq_2yrs INTEGER,
            inq_last_6mths INTEGER,
            open_acc INTEGER,
            pub_rec INTEGER,
            revol_bal REAL,
            revol_util REAL,
            total_pymnt REAL,
            total_rec_prncp REAL,
            total_rec_int REAL,
            last_pymnt_d TEXT
        )
    """)


def ingest(csv_path: Path = DEFAULT_CSV_PATH, db_path: str = "data/auditlens.db") -> int:
    conn = sqlite3.connect(db_path)
    try:
        create_loans_table(conn)
        conn.execute("DELETE FROM loans")
        placeholders = ", ".join(f":{c}" for c in LOANS_COLUMNS)
        # Column names come from the module-level LOANS_COLUMNS constant, not user input.
        insert_sql = f"INSERT INTO loans ({', '.join(LOANS_COLUMNS)}) VALUES ({placeholders})"  # noqa: S608
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = [transform_row(row, loan_id=i) for i, row in enumerate(reader, start=1)]
        conn.executemany(insert_sql, rows)
        conn.commit()
        return len(rows)
    finally:
        conn.close()


if __name__ == "__main__":
    count = ingest()
    print(f"Ingested {count} loans into data/auditlens.db")
