"""AL-401/405: FastAPI service for AuditLens.

Endpoints (PRD section 7):
  GET  /health
  POST /audit/{loan_id}
  GET  /audit/{loan_id}/history
  GET  /evals/latest
  POST /evals/run            (auth-gated, dev only)

Request-scoped structured logging (AL-405) binds a request_id and records
loan_id, latency, and outcome for each call.
"""

import os
import time
import uuid

import structlog
from fastapi import Depends, FastAPI, Header, HTTPException, Request

from auditlens.agent.orchestrator import run_audit
from auditlens.api.models import (
    AuditResponse,
    EvalRunSummary,
    HealthResponse,
)
from auditlens.config import DB_PATH, MODEL
from auditlens.db.audit_store import get_audit_history, save_audit_report
from auditlens.evals.persistence import get_latest_eval_run
from auditlens.evals.runner import run_all_suites
from auditlens.logging_config import configure_logging

logger = structlog.get_logger("auditlens.api")

ADMIN_TOKEN_ENV = "AUDITLENS_ADMIN_TOKEN"


# --- Dependency seams (overridable in tests to avoid real API calls) ----------


def get_audit_runner():
    return run_audit


def get_eval_runner():
    return run_all_suites


def require_admin(x_admin_token: str | None = Header(default=None)):
    expected = os.environ.get(ADMIN_TOKEN_ENV)
    if not expected:
        raise HTTPException(
            status_code=503, detail="Admin operations are disabled (no token configured)."
        )
    if x_admin_token != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing admin token.")


def create_app() -> FastAPI:
    configure_logging(os.environ.get("AUDITLENS_LOG_LEVEL", "INFO"))
    app = FastAPI(
        title="AuditLens",
        description="A Claude-native loan-audit agent.",
        version="0.1.0",
    )

    @app.middleware("http")
    async def logging_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id, path=request.url.path)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            latency_ms = round((time.perf_counter() - start) * 1000, 1)
            logger.info(
                "request_completed",
                method=request.method,
                latency_ms=latency_ms,
            )
        response.headers["X-Request-ID"] = request_id
        return response

    @app.get("/health", response_model=HealthResponse)
    def health():
        return HealthResponse(status="ok")

    @app.post("/audit/{loan_id}", response_model=AuditResponse)
    def audit(loan_id: int, runner=Depends(get_audit_runner)):
        structlog.contextvars.bind_contextvars(loan_id=loan_id)
        result = runner(loan_id, db_path=DB_PATH)

        if result.report is None:
            logger.warning("audit_incomplete", outcome="incomplete", reason=result.reason)
            return AuditResponse(
                loan_id=loan_id,
                incomplete=True,
                model_version=result.model_version,
                iterations=result.iterations,
                total_tokens=result.total_tokens,
                reason=result.reason,
            )

        save_audit_report(result.report, model_version=result.model_version, db_path=DB_PATH)
        logger.info("audit_completed", outcome=result.report.risk_tier)
        return AuditResponse(
            loan_id=loan_id,
            incomplete=False,
            risk_tier=result.report.risk_tier,
            flags=result.report.flags,
            evidence=result.report.evidence,
            agent_reasoning_summary=result.report.agent_reasoning_summary,
            model_version=result.model_version,
            iterations=result.iterations,
            total_tokens=result.total_tokens,
        )

    @app.get("/audit/{loan_id}/history")
    def audit_history(loan_id: int):
        return {"loan_id": loan_id, "history": get_audit_history(loan_id, db_path=DB_PATH)}

    @app.get("/evals/latest", response_model=EvalRunSummary)
    def evals_latest():
        latest = get_latest_eval_run(db_path=DB_PATH)
        if latest is None:
            raise HTTPException(status_code=404, detail="No eval runs recorded yet.")
        return EvalRunSummary(**latest)

    @app.post("/evals/run", response_model=EvalRunSummary, dependencies=[Depends(require_admin)])
    def evals_run(
        capability_limit: int = 4, consistency_n: int = 3, eval_runner=Depends(get_eval_runner)
    ):
        report = eval_runner(
            db_path=DB_PATH,
            model_version=MODEL,
            capability_limit=capability_limit,
            consistency_n=consistency_n,
        )
        return EvalRunSummary(
            run_id=report.run_id,
            model_version=report.model_version,
            overall_passed=report.overall_passed,
            suites=[s.to_dict() for s in report.suites],
        )

    return app


app = create_app()
