"""API request/response schemas."""

from pydantic import BaseModel

from auditlens.agent.schemas import Flag, RiskTier


class HealthResponse(BaseModel):
    status: str = "ok"


class AuditResponse(BaseModel):
    loan_id: int
    incomplete: bool
    # Present when the audit completed.
    risk_tier: RiskTier | None = None
    flags: list[Flag] = []
    evidence: list[str] = []
    agent_reasoning_summary: str | None = None
    # Metadata.
    model_version: str
    iterations: int
    total_tokens: int
    reason: str | None = None  # populated when incomplete


class EvalRunSummary(BaseModel):
    run_id: str
    created_at: str | None = None
    model_version: str | None = None
    overall_passed: bool
    suites: list[dict]
