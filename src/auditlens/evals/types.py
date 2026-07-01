"""Shared types for the eval harness.

`audit_fn` is the injectable seam that lets every suite be unit-tested with a
fake agent (no API calls): a callable `(loan_id, db_path) -> AuditRunResult`.
The default is a thin wrapper over `run_audit`.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from auditlens.agent.orchestrator import AuditRunResult, run_audit

# PRD section 1.3 success thresholds.
CAPABILITY_THRESHOLD = 0.90
SECURITY_THRESHOLD = 1.00  # zero tolerance
CONSISTENCY_THRESHOLD = 0.95

TIER_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


class AuditFn(Protocol):
    def __call__(self, loan_id: int, db_path: str) -> AuditRunResult: ...


def default_audit_fn(loan_id: int, db_path: str) -> AuditRunResult:
    return run_audit(loan_id, db_path=db_path)


@dataclass
class SuiteResult:
    name: str
    passed: bool
    pass_rate: float
    threshold: float
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "pass_rate": round(self.pass_rate, 4),
            "threshold": self.threshold,
            "details": self.details,
        }


def make_audit_fn() -> Callable[[int, str], AuditRunResult]:
    return default_audit_fn
