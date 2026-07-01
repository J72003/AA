"""API tests via FastAPI TestClient. The agent and eval runners are dependency-
overridden with fakes so no real API calls are made.
"""

import sqlite3

import pytest
from fastapi.testclient import TestClient

import auditlens.api.app as app_module
from auditlens.agent.orchestrator import AuditRunResult
from auditlens.agent.schemas import AuditReport, Flag
from auditlens.api.app import (
    create_app,
    get_audit_runner,
    get_eval_runner,
)
from auditlens.db.migrate import run_migrations


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / "api.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE loans (loan_id INTEGER PRIMARY KEY, grade TEXT)")
    conn.close()
    run_migrations(path)
    # Point the app's module-level DB_PATH at the temp DB.
    monkeypatch.setattr(app_module, "DB_PATH", path)
    return path


@pytest.fixture
def client(db_path):
    return TestClient(create_app())


def _complete_result(loan_id=1, tier="MEDIUM"):
    return AuditRunResult(
        loan_id=loan_id,
        report=AuditReport(
            loan_id=loan_id,
            risk_tier=tier,
            flags=[Flag(type="high_dti", severity="MEDIUM", evidence="dti=38.2")],
            evidence=["dti=38.2"],
            agent_reasoning_summary="DTI above threshold.",
        ),
        incomplete=False,
        model_version="fake-model",
        iterations=3,
        total_tokens=1000,
    )


def _incomplete_result(loan_id=1):
    return AuditRunResult(
        loan_id=loan_id,
        report=None,
        incomplete=True,
        model_version="fake-model",
        iterations=10,
        total_tokens=99999,
        reason="iteration cap reached",
    )


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_audit_returns_structured_report(client):
    app = client.app
    app.dependency_overrides[get_audit_runner] = lambda: (
        lambda loan_id, db_path: _complete_result(loan_id)
    )
    resp = client.post("/audit/1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["loan_id"] == 1
    assert body["incomplete"] is False
    assert body["risk_tier"] == "MEDIUM"
    assert body["flags"][0]["type"] == "high_dti"
    assert body["model_version"] == "fake-model"
    assert "X-Request-ID" in resp.headers


def test_audit_persists_and_history_returns_it(client):
    app = client.app
    app.dependency_overrides[get_audit_runner] = lambda: (
        lambda loan_id, db_path: _complete_result(loan_id)
    )
    client.post("/audit/1")
    client.post("/audit/1")

    resp = client.get("/audit/1/history")
    assert resp.status_code == 200
    history = resp.json()["history"]
    assert len(history) == 2
    assert history[0]["risk_tier"] == "MEDIUM"
    assert history[0]["flags"][0]["severity"] == "MEDIUM"


def test_audit_incomplete_returns_flag(client):
    app = client.app
    app.dependency_overrides[get_audit_runner] = lambda: (
        lambda loan_id, db_path: _incomplete_result(loan_id)
    )
    resp = client.post("/audit/1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["incomplete"] is True
    assert body["risk_tier"] is None
    assert "iteration cap" in body["reason"]


def test_audit_history_empty_for_unknown_loan(client):
    resp = client.get("/audit/999/history")
    assert resp.status_code == 200
    assert resp.json() == {"loan_id": 999, "history": []}


def test_evals_latest_404_when_none(client):
    resp = client.get("/evals/latest")
    assert resp.status_code == 404


def test_evals_latest_returns_persisted_run(client, db_path):
    from auditlens.evals.persistence import save_eval_run

    save_eval_run(
        "run-x", "fake-model", True, [{"name": "capability", "pass_rate": 1.0}], db_path=db_path
    )
    resp = client.get("/evals/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_id"] == "run-x"
    assert body["overall_passed"] is True


def test_evals_run_requires_admin_token(client):
    # No AUDITLENS_ADMIN_TOKEN configured => 503.
    resp = client.post("/evals/run")
    assert resp.status_code == 503


def test_evals_run_with_admin_token(client, monkeypatch):
    monkeypatch.setenv("AUDITLENS_ADMIN_TOKEN", "secret")
    app = client.app

    class FakeSuite:
        def __init__(self, name):
            self.name = name

        def to_dict(self):
            return {"name": self.name, "passed": True, "pass_rate": 1.0}

    class FakeReport:
        run_id = "run-eval"
        model_version = "fake-model"
        overall_passed = True
        suites = [FakeSuite("capability")]

    app.dependency_overrides[get_eval_runner] = lambda: lambda **kwargs: FakeReport()

    resp = client.post("/evals/run", headers={"X-Admin-Token": "secret"})
    assert resp.status_code == 200
    assert resp.json()["run_id"] == "run-eval"

    resp_bad = client.post("/evals/run", headers={"X-Admin-Token": "wrong"})
    assert resp_bad.status_code == 401
