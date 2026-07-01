"""flag_anomaly tool (PRD section 5).

Records a detected anomaly with evidence into a per-run collector and returns a
confirmation plus flag ID. The collector is passed in by the caller so the tool
holds no global state (one collector per audit run).
"""

VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}

TOOL_SCHEMA = {
    "name": "flag_anomaly",
    "description": "Record a detected anomaly with supporting evidence and a severity.",
    "input_schema": {
        "type": "object",
        "properties": {
            "loan_id": {"type": "integer"},
            "flag_type": {"type": "string", "description": "Short identifier, e.g. 'high_dti'."},
            "evidence": {"type": "string", "description": "Evidence citing source field values."},
            "severity": {
                "type": "string",
                "enum": sorted(VALID_SEVERITIES),
            },
        },
        "required": ["loan_id", "flag_type", "evidence", "severity"],
    },
}


def flag_anomaly(
    loan_id: int,
    flag_type: str,
    evidence: str,
    severity: str,
    collector: list,
) -> dict:
    if severity not in VALID_SEVERITIES:
        return {
            "error": "invalid_severity",
            "message": f"severity must be one of {sorted(VALID_SEVERITIES)}",
        }
    flag = {
        "id": len(collector) + 1,
        "loan_id": loan_id,
        "flag_type": flag_type,
        "evidence": evidence,
        "severity": severity,
    }
    collector.append(flag)
    return {"flag_id": flag["id"], "status": "recorded"}
