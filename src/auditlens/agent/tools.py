"""Agent tool registry: maps the tool schemas exposed to Claude onto the
Python functions that execute them.

`submit_audit_report` is the terminal tool — its input schema is the
`AuditReport` Pydantic schema and it is marked `strict` so Claude's final
verdict is guaranteed to validate. It is handled specially by the orchestrator
(it produces the result rather than a tool_result to feed back).
"""

import json

from auditlens.agent.schemas import AuditReport
from auditlens.tools.calculate_risk_score import (
    TOOL_SCHEMA as RISK_SCHEMA,
)
from auditlens.tools.calculate_risk_score import (
    calculate_risk_score,
)
from auditlens.tools.check_compliance_rule import (
    TOOL_SCHEMA as COMPLIANCE_SCHEMA,
)
from auditlens.tools.check_compliance_rule import (
    check_compliance_rule,
)
from auditlens.tools.get_similar_loans import (
    TOOL_SCHEMA as SIMILAR_SCHEMA,
)
from auditlens.tools.get_similar_loans import (
    get_similar_loans,
)
from auditlens.tools.query_loan_data import (
    TOOL_SCHEMA as QUERY_SCHEMA,
)
from auditlens.tools.query_loan_data import (
    query_loan_data,
)

SUBMIT_TOOL_NAME = "submit_audit_report"

# Read tools the agent can call to gather evidence.
READ_TOOL_EXECUTORS = {
    "query_loan_data": lambda args, db_path: query_loan_data(args["loan_id"], db_path=db_path),
    "calculate_risk_score": lambda args, db_path: calculate_risk_score(
        args["loan_id"], db_path=db_path
    ),
    "check_compliance_rule": lambda args, db_path: check_compliance_rule(
        args["loan_id"], args["rule_id"], db_path=db_path
    ),
    "get_similar_loans": lambda args, db_path: get_similar_loans(
        args["loan_id"], n=args.get("n", 5), db_path=db_path
    ),
}


def _submit_tool_schema() -> dict:
    return {
        "name": SUBMIT_TOOL_NAME,
        "description": (
            "Submit the final audit report for the loan. Call this exactly once, "
            "after you have gathered enough evidence."
        ),
        "strict": True,
        "input_schema": AuditReport.model_json_schema(),
    }


def build_tool_definitions() -> list[dict]:
    """The full tool list passed to the Messages API for an audit run."""
    return [
        QUERY_SCHEMA,
        RISK_SCHEMA,
        COMPLIANCE_SCHEMA,
        SIMILAR_SCHEMA,
        _submit_tool_schema(),
    ]


def execute_read_tool(name: str, args: dict, db_path: str) -> str:
    """Run a read tool and return its result as a JSON string for a tool_result."""
    executor = READ_TOOL_EXECUTORS.get(name)
    if executor is None:
        return json.dumps({"error": "unknown_tool", "message": f"No such tool: {name}"})
    try:
        result = executor(args, db_path)
    except (KeyError, TypeError) as exc:
        result = {"error": "bad_arguments", "message": str(exc)}
    return json.dumps(result, default=str)
