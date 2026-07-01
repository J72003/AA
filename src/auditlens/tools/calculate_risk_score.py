"""AL-103: calculate_risk_score tool.

Deterministic, non-LLM risk scoring from structured loan features. The agent
treats this tool's output as ground truth rather than estimating a risk
number itself — code does the math, the model does judgment/synthesis.
"""

from auditlens.config import DB_PATH
from auditlens.tools.query_loan_data import query_loan_data

TOOL_SCHEMA = {
    "name": "calculate_risk_score",
    "description": "Compute a deterministic numeric risk score and tier for a loan from structured features.",
    "input_schema": {
        "type": "object",
        "properties": {
            "loan_id": {"type": "integer", "description": "The loan ID to score."},
        },
        "required": ["loan_id"],
    },
}

GRADE_POINTS = {"A": 0, "B": 5, "C": 10, "D": 20, "E": 30, "F": 40, "G": 50}

HIGH_RISK_STATUSES = {"Charged Off", "Default"}
LOW_RISK_STATUS_SUBSTRING = "Late"

LOW_MEDIUM_BOUNDARY = 30
MEDIUM_HIGH_BOUNDARY = 60


def _dti_points(dti: float | None) -> int:
    if dti is None:
        return 0
    if dti > 40:
        return 30
    if dti > 35:
        return 20
    if dti > 25:
        return 10
    return 0


def _revol_util_points(revol_util: float | None) -> int:
    if revol_util is None:
        return 0
    if revol_util > 90:
        return 15
    if revol_util > 70:
        return 10
    if revol_util > 50:
        return 5
    return 0


def _status_points(loan_status: str | None) -> int:
    if loan_status is None:
        return 0
    if loan_status in HIGH_RISK_STATUSES:
        return 40
    if LOW_RISK_STATUS_SUBSTRING in loan_status:
        return 25
    return 0


def _loan_to_income_points(loan_amnt: float | None, annual_inc: float | None) -> int:
    if not loan_amnt or not annual_inc:
        return 0
    return 10 if loan_amnt > annual_inc * 0.5 else 0


def _tier_for_score(score: int) -> str:
    if score < LOW_MEDIUM_BOUNDARY:
        return "LOW"
    if score < MEDIUM_HIGH_BOUNDARY:
        return "MEDIUM"
    return "HIGH"


def calculate_risk_score(loan_id: int, db_path: str = DB_PATH) -> dict:
    loan = query_loan_data(loan_id, db_path=db_path)
    if "error" in loan:
        return loan

    score = 0
    score += _dti_points(loan.get("dti"))
    score += min(15, (loan.get("delinq_2yrs") or 0) * 15)
    score += min(40, (loan.get("pub_rec") or 0) * 20)
    score += _revol_util_points(loan.get("revol_util"))
    score += GRADE_POINTS.get(loan.get("grade"), 0)
    score += _status_points(loan.get("loan_status"))
    score += _loan_to_income_points(loan.get("loan_amnt"), loan.get("annual_inc"))

    return {
        "loan_id": loan_id,
        "score": score,
        "tier": _tier_for_score(score),
    }
