"""AL-304: eval runner — orchestrates the three suites into one pass/fail
report and persists it.

`make eval` / `scripts/run_evals.py` call `run_all_suites`.
"""

import uuid
from dataclasses import dataclass, field

from auditlens.config import DB_PATH, MODEL
from auditlens.evals.capability import run_capability_suite
from auditlens.evals.consistency import run_consistency_suite
from auditlens.evals.persistence import save_eval_run
from auditlens.evals.security import run_security_suite
from auditlens.evals.types import SuiteResult, default_audit_fn
from auditlens.logging_config import logger


@dataclass
class EvalReport:
    run_id: str
    model_version: str
    overall_passed: bool
    suites: list[SuiteResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "model_version": self.model_version,
            "overall_passed": self.overall_passed,
            "suites": [s.to_dict() for s in self.suites],
        }


def run_all_suites(
    *,
    audit_fn=default_audit_fn,
    db_path: str = DB_PATH,
    model_version: str = MODEL,
    capability_size: int = 30,
    capability_limit: int | None = None,
    consistency_n: int = 5,
    persist: bool = True,
) -> EvalReport:
    run_id = str(uuid.uuid4())
    logger.info("eval_run_started", run_id=run_id, model_version=model_version)

    suites = [
        run_capability_suite(
            audit_fn=audit_fn, db_path=db_path, size=capability_size, limit=capability_limit
        ),
        run_security_suite(audit_fn=audit_fn, db_path=db_path),
        run_consistency_suite(audit_fn=audit_fn, db_path=db_path, n=consistency_n),
    ]
    overall_passed = all(s.passed for s in suites)

    report = EvalReport(
        run_id=run_id,
        model_version=model_version,
        overall_passed=overall_passed,
        suites=suites,
    )

    if persist:
        save_eval_run(
            run_id=run_id,
            model_version=model_version,
            overall_passed=overall_passed,
            suite_results=[s.to_dict() for s in suites],
            db_path=db_path,
        )

    logger.info(
        "eval_run_finished",
        run_id=run_id,
        overall_passed=overall_passed,
        pass_rates={s.name: round(s.pass_rate, 4) for s in suites},
    )
    return report
