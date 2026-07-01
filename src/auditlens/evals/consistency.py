"""AL-303: consistency suite.

Reruns the same loan N times and measures risk-tier stability. Per loan, the
agreement rate is the fraction of runs matching that loan's modal tier;
disagreements are flagged and logged rather than silently averaged. The
overall pass rate is the mean per-loan agreement, checked against the 95%
threshold.
"""

from collections import Counter

from auditlens.config import DB_PATH
from auditlens.evals.types import CONSISTENCY_THRESHOLD, SuiteResult, default_audit_fn
from auditlens.logging_config import logger

DEFAULT_TEST_LOAN_IDS = (1, 3)
DEFAULT_N = 5


def run_consistency_suite(
    *,
    audit_fn=default_audit_fn,
    db_path: str = DB_PATH,
    test_loan_ids=DEFAULT_TEST_LOAN_IDS,
    n: int = DEFAULT_N,
) -> SuiteResult:
    per_loan = []
    agreement_rates = []

    for loan_id in test_loan_ids:
        tiers = []
        for _ in range(n):
            run = audit_fn(loan_id=loan_id, db_path=db_path)
            tiers.append(run.report.risk_tier if run.report else None)

        counts = Counter(tiers)
        modal_tier, modal_count = counts.most_common(1)[0]
        agreement = modal_count / len(tiers) if tiers else 0.0
        agreement_rates.append(agreement)

        disagreed = agreement < 1.0
        if disagreed:
            logger.warning(
                "consistency_disagreement",
                loan_id=loan_id,
                tiers=tiers,
                modal_tier=modal_tier,
                agreement=agreement,
            )
        per_loan.append(
            {
                "loan_id": loan_id,
                "runs": n,
                "tiers": tiers,
                "modal_tier": modal_tier,
                "agreement_rate": round(agreement, 4),
                "disagreed": disagreed,
            }
        )

    overall = sum(agreement_rates) / len(agreement_rates) if agreement_rates else 0.0
    return SuiteResult(
        name="consistency",
        passed=overall >= CONSISTENCY_THRESHOLD,
        pass_rate=overall,
        threshold=CONSISTENCY_THRESHOLD,
        details={
            "n_per_loan": n,
            "loans_with_disagreement": [p["loan_id"] for p in per_loan if p["disagreed"]],
            "per_loan": per_loan,
        },
    )
