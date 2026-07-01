import sqlite3

import pytest

from auditlens.db.seed_rules import SEED_RULES, seed_compliance_rules
from auditlens.tools.check_compliance_rule import RULE_EVALUATORS


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


def test_seed_compliance_rules_inserts_all_seed_rules(db_path):
    inserted = seed_compliance_rules(db_path=db_path)
    assert inserted == len(SEED_RULES)
    assert len(SEED_RULES) >= 5

    conn = sqlite3.connect(db_path)
    count = conn.execute("SELECT COUNT(*) FROM compliance_rules").fetchone()[0]
    conn.close()
    assert count == len(SEED_RULES)


def test_seed_compliance_rules_is_idempotent(db_path):
    seed_compliance_rules(db_path=db_path)
    second_run_inserted = seed_compliance_rules(db_path=db_path)
    assert second_run_inserted == 0


def test_every_seed_rule_has_a_registered_evaluator():
    for rule in SEED_RULES:
        assert rule["rule_name"] in RULE_EVALUATORS
