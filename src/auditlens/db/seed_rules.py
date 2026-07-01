"""AL-104: seeds compliance_rules with the rule set check_compliance_rule
evaluates against.

`rule_logic` is a human-readable description of the check (shown to the
agent/auditor); the actual executable check lives in
`auditlens.tools.check_compliance_rule.RULE_EVALUATORS`, keyed by
`rule_name`, so the two stay in one-to-one correspondence.
"""

import sqlite3

from auditlens.db.migrate import create_compliance_rules_table

SEED_RULES = [
    {
        "rule_name": "max_dti",
        "rule_description": "Borrower debt-to-income ratio must not exceed policy threshold.",
        "rule_logic": "dti <= 45",
        "severity": "HIGH",
    },
    {
        "rule_name": "min_annual_income",
        "rule_description": "Borrower must meet minimum annual income requirement.",
        "rule_logic": "annual_inc >= 20000",
        "severity": "HIGH",
    },
    {
        "rule_name": "max_loan_to_income_ratio",
        "rule_description": "Loan amount must not exceed 80% of borrower's annual income.",
        "rule_logic": "loan_amnt <= annual_inc * 0.8",
        "severity": "MEDIUM",
    },
    {
        "rule_name": "income_verification_required_for_large_loans",
        "rule_description": "Loans over $25,000 must have verified income.",
        "rule_logic": "loan_amnt <= 25000 OR verification_status != 'Not Verified'",
        "severity": "CRITICAL",
    },
    {
        "rule_name": "no_recent_severe_delinquency_for_prime_grades",
        "rule_description": "Grade A/B loans must have no delinquencies in the last 2 years.",
        "rule_logic": "grade NOT IN ('A', 'B') OR delinq_2yrs = 0",
        "severity": "MEDIUM",
    },
    {
        "rule_name": "max_revolving_utilization",
        "rule_description": "Revolving credit utilization must not exceed 90%.",
        "rule_logic": "revol_util <= 90",
        "severity": "LOW",
    },
    {
        "rule_name": "public_record_disclosure",
        "rule_description": "Loans with more than one adverse public record require manual review flag.",
        "rule_logic": "pub_rec <= 1",
        "severity": "MEDIUM",
    },
    {
        "rule_name": "interest_rate_ceiling",
        "rule_description": "Interest rate must not exceed the 36% APR policy ceiling.",
        "rule_logic": "int_rate <= 36",
        "severity": "CRITICAL",
    },
]


def seed_compliance_rules(db_path: str = "data/auditlens.db") -> int:
    conn = sqlite3.connect(db_path)
    try:
        create_compliance_rules_table(conn)
        existing = {
            row[0] for row in conn.execute("SELECT rule_name FROM compliance_rules")
        }
        to_insert = [r for r in SEED_RULES if r["rule_name"] not in existing]
        conn.executemany(
            "INSERT INTO compliance_rules (rule_name, rule_description, rule_logic, severity) "
            "VALUES (:rule_name, :rule_description, :rule_logic, :severity)",
            to_insert,
        )
        conn.commit()
        return len(to_insert)
    finally:
        conn.close()


if __name__ == "__main__":
    inserted = seed_compliance_rules()
    print(f"Inserted {inserted} new compliance rules.")
