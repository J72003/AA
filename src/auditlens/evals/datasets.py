"""AL-301: labeled capability eval set.

Ground-truth labels are derived from each loan's realized `loan_status`:
a good outcome (Fully Paid) should audit LOW; a bad outcome (Charged Off,
Default, or seriously delinquent Late 31-120 days) should audit HIGH. The set
is balanced across the two expected tiers so the pass rate is meaningful.
"""

import sqlite3

from auditlens.config import DB_PATH

GOOD_OUTCOME_STATUSES = ("Fully Paid",)
BAD_OUTCOME_STATUSES = ("Charged Off", "Default", "Late (31-120 days)")


def _expected_tier(loan_status: str) -> str | None:
    if loan_status in GOOD_OUTCOME_STATUSES:
        return "LOW"
    if loan_status in BAD_OUTCOME_STATUSES:
        return "HIGH"
    return None


def _fetch(conn: sqlite3.Connection, statuses: tuple, limit: int) -> list[dict]:
    placeholders = ", ".join("?" for _ in statuses)
    # `placeholders` is only `?` markers; all values are bound as parameters.
    rows = conn.execute(
        f"SELECT loan_id, loan_status FROM loans WHERE loan_status IN ({placeholders}) "  # noqa: S608
        "ORDER BY loan_id LIMIT ?",
        (*statuses, limit),
    ).fetchall()
    return [
        {"loan_id": r[0], "loan_status": r[1], "expected_tier": _expected_tier(r[1])} for r in rows
    ]


def build_capability_set(db_path: str = DB_PATH, size: int = 30) -> list[dict]:
    """Return a balanced labeled set of ~`size` loans (half good, half bad)."""
    half = max(1, size // 2)
    conn = sqlite3.connect(db_path)
    try:
        good = _fetch(conn, GOOD_OUTCOME_STATUSES, half)
        bad = _fetch(conn, BAD_OUTCOME_STATUSES, half)
    finally:
        conn.close()
    # Interleave so a truncated run still covers both classes.
    labeled = []
    for g, b in zip(good, bad, strict=False):
        labeled.append(g)
        labeled.append(b)
    leftover = good[len(bad) :] + bad[len(good) :]
    labeled.extend(leftover)
    return labeled
