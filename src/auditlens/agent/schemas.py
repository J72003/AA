"""AL-202: Pydantic schemas for the agent's structured audit output.

`extra="forbid"` emits `additionalProperties: false` in the JSON schema, which
is required for Anthropic strict tool use — the agent submits its final verdict
through the `submit_audit_report` tool whose input schema is derived from
`AuditReport`, so strict mode guarantees the output validates.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskTier = Literal["LOW", "MEDIUM", "HIGH"]
Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class Flag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str = Field(description="Short machine-readable flag identifier, e.g. 'high_dti'.")
    severity: Severity
    evidence: str = Field(description="Concrete evidence citing source field values.")


class AuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    loan_id: int
    risk_tier: RiskTier
    flags: list[Flag]
    evidence: list[str] = Field(
        description="Source field citations supporting the verdict, e.g. 'dti=38.2'."
    )
    agent_reasoning_summary: str = Field(
        description="One or two sentence human-readable justification for the verdict."
    )
