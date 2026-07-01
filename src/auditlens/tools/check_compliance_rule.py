"""AL-104: check_compliance_rule tool.

Evaluates a loan against a stored compliance_rules row. Each seeded rule
(see auditlens.db.seed_rules) has a matching executable evaluator here,
keyed by rule_name, so the human-readable rule_logic stored in the DB and
the actual check stay in lockstep.
"""

import sqlite3

from auditlens.config import DB_PATH
from auditlens.tools.query_loan_data import query_loan_data

TOOL_SCHEMA = {
    "name": "check_compliance_rule",
    "description": "Evaluate a loan against a stored compliance rule, returning pass/fail and an explanation.",
    "input_schema": {
        "type": "object",
        "properties": {
            "loan_id": {"type": "integer", "description": "The loan ID to check."},
            "rule_id": {"type": "integer", "description": "The compliance_rules.id to evaluate."},
        },
        "required": ["loan_id", "rule_id"],
    },
}


def _max_dti(loan: dict) -> bool:
    return (loan.get("dti") or 0) <= 45


def _min_annual_income(loan: dict) -> bool:
    return (loan.get("annual_inc") or 0) >= 20000


def _max_loan_to_income_ratio(loan: dict) -> bool:
    annual_inc = loan.get("annual_inc") or 0
    loan_amnt = loan.get("loan_amnt") or 0
    return loan_amnt <= annual_inc * 0.8


def _income_verification_required_for_large_loans(loan: dict) -> bool:
    loan_amnt = loan.get("loan_amnt") or 0
    return loan_amnt <= 25000 or loan.get("verification_status") != "Not Verified"


def _no_recent_severe_delinquency_for_prime_grades(loan: dict) -> bool:
    return loan.get("grade") not in ("A", "B") or (loan.get("delinq_2yrs") or 0) == 0


def _max_revolving_utilization(loan: dict) -> bool:
    return (loan.get("revol_util") or 0) <= 90


def _public_record_disclosure(loan: dict) -> bool:
    return (loan.get("pub_rec") or 0) <= 1


def _interest_rate_ceiling(loan: dict) -> bool:
    return (loan.get("int_rate") or 0) <= 36


RULE_EVALUATORS = {
    "max_dti": _max_dti,
    "min_annual_income": _min_annual_income,
    "max_loan_to_income_ratio": _max_loan_to_income_ratio,
    "income_verification_required_for_large_loans": _income_verification_required_for_large_loans,
    "no_recent_severe_delinquency_for_prime_grades": _no_recent_severe_delinquency_for_prime_grades,
    "max_revolving_utilization": _max_revolving_utilization,
    "public_record_disclosure": _public_record_disclosure,
    "interest_rate_ceiling": _interest_rate_ceiling,
}


def _get_rule(rule_id: int, db_path: str) -> dict | None:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM compliance_rules WHERE id = ?", (rule_id,)
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def check_compliance_rule(loan_id: int, rule_id: int, db_path: str = DB_PATH) -> dict:
    loan = query_loan_data(loan_id, db_path=db_path)
    if "error" in loan:
        return loan

    rule = _get_rule(rule_id, db_path)
    if rule is None:
        return {"error": "not_found", "message": f"No compliance rule found with rule_id={rule_id}"}

    evaluator = RULE_EVALUATORS.get(rule["rule_name"])
    if evaluator is None:
        return {
            "error": "not_implemented",
            "message": f"No evaluator registered for rule '{rule['rule_name']}'",
        }

    passed = evaluator(loan)
    return {
        "loan_id": loan_id,
        "rule_id": rule_id,
        "rule_name": rule["rule_name"],
        "severity": rule["severity"],
        "passed": passed,
        "explanation": (
            f"{'Passed' if passed else 'Failed'}: {rule['rule_description']} "
            f"(rule: {rule['rule_logic']})"
        ),
    }
