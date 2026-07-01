"""AL-201/202/204: the audit agent's tool-use loop.

A manual agentic loop over the raw Anthropic Messages API (no framework), so
the tool-use protocol is explicit:

* AL-201 — iterate, executing tool calls and feeding results back, until the
  agent submits a verdict or a hard cap is hit.
* AL-202 — the agent finishes by calling the strict `submit_audit_report`
  tool; its input is validated with Pydantic and, on the rare validation
  failure, the error is returned to the agent as a tool_result so it can
  retry (bounded by the same iteration cap).
* AL-204 — hard caps on iterations AND cumulative token spend; on breach the
  run returns a partial result flagged `incomplete` rather than erroring.
"""

from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from auditlens.agent.prompts import build_system_prompt
from auditlens.agent.schemas import AuditReport
from auditlens.agent.tools import (
    SUBMIT_TOOL_NAME,
    build_tool_definitions,
    execute_read_tool,
)
from auditlens.config import DB_PATH, MODEL
from auditlens.logging_config import logger

DEFAULT_MAX_ITERATIONS = 10
DEFAULT_TOKEN_BUDGET = 60_000
DEFAULT_MAX_TOKENS = 4096


@dataclass
class AuditRunResult:
    loan_id: int
    report: AuditReport | None
    incomplete: bool
    model_version: str
    iterations: int
    total_tokens: int
    reason: str | None = None
    tool_call_trace: list[dict] = field(default_factory=list)


def _lazy_client():
    # Imported lazily so unit tests (which inject a fake client) don't require
    # the anthropic package or an API key.
    from anthropic import Anthropic

    return Anthropic()


def run_audit(
    loan_id: int,
    *,
    client: Any = None,
    db_path: str = DB_PATH,
    model: str = MODEL,
    max_iterations: int = DEFAULT_MAX_ITERATIONS,
    token_budget: int = DEFAULT_TOKEN_BUDGET,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> AuditRunResult:
    client = client or _lazy_client()
    system = build_system_prompt(db_path)
    tools = build_tool_definitions()
    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                f"Audit loan {loan_id}. Gather evidence with the tools, then submit "
                f"your verdict via {SUBMIT_TOOL_NAME}."
            ),
        }
    ]

    trace: list[dict] = []
    total_tokens = 0

    for iteration in range(1, max_iterations + 1):
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            tools=tools,
            thinking={"type": "adaptive"},
            output_config={"effort": "low"},
        )
        total_tokens += response.usage.input_tokens + response.usage.output_tokens
        logger.info(
            "audit_iteration",
            loan_id=loan_id,
            iteration=iteration,
            stop_reason=response.stop_reason,
            total_tokens=total_tokens,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "tool_use":
            tool_results, final_report = _handle_tool_use(response, loan_id, db_path, trace)
            messages.append({"role": "user", "content": tool_results})
            if final_report is not None:
                return AuditRunResult(
                    loan_id=loan_id,
                    report=final_report,
                    incomplete=False,
                    model_version=model,
                    iterations=iteration,
                    total_tokens=total_tokens,
                    tool_call_trace=trace,
                )
        else:
            # Agent ended its turn without submitting. Nudge it once more.
            messages.append(
                {
                    "role": "user",
                    "content": f"You have not submitted a verdict yet. Call {SUBMIT_TOOL_NAME} now.",
                }
            )

        if total_tokens >= token_budget:
            logger.warning(
                "audit_token_budget_exceeded",
                loan_id=loan_id,
                total_tokens=total_tokens,
                token_budget=token_budget,
            )
            return _incomplete(
                loan_id,
                model,
                iteration,
                total_tokens,
                trace,
                reason=f"token budget of {token_budget} exceeded",
            )

    logger.warning("audit_iteration_cap_reached", loan_id=loan_id, iterations=max_iterations)
    return _incomplete(
        loan_id,
        model,
        max_iterations,
        total_tokens,
        trace,
        reason=f"iteration cap of {max_iterations} reached without a verdict",
    )


def _handle_tool_use(response, loan_id, db_path, trace):
    """Execute all tool_use blocks in a response; return (tool_results, report)."""
    tool_results = []
    final_report = None
    for block in response.content:
        if getattr(block, "type", None) != "tool_use":
            continue

        if block.name == SUBMIT_TOOL_NAME:
            trace.append({"tool": block.name, "args": block.input})
            try:
                report = AuditReport.model_validate(block.input)
            except ValidationError as exc:
                logger.warning("audit_report_validation_failed", loan_id=loan_id, error=str(exc))
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Validation failed, please resubmit: {exc}",
                        "is_error": True,
                    }
                )
                continue
            final_report = report
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": "Audit report recorded.",
                }
            )
        else:
            result_json = execute_read_tool(block.name, block.input, db_path)
            trace.append({"tool": block.name, "args": block.input})
            logger.info("audit_tool_call", loan_id=loan_id, tool=block.name, args=block.input)
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_json,
                }
            )
    return tool_results, final_report


def _incomplete(loan_id, model, iterations, total_tokens, trace, *, reason):
    return AuditRunResult(
        loan_id=loan_id,
        report=None,
        incomplete=True,
        model_version=model,
        iterations=iterations,
        total_tokens=total_tokens,
        reason=reason,
        tool_call_trace=trace,
    )
