# AuditLens

<!-- Replace OWNER/REPO once this repo is pushed to GitHub so the badge renders. -->
[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)

**A Claude-native loan-audit agent.** AuditLens audits consumer loan records for
risk signals, policy violations, and data-quality anomalies. It wraps the raw
Anthropic Messages API in a **tool-use loop** (no framework), gives the agent
tools to query a real lending dataset, and produces a structured, evidence-backed
audit report per loan — validated by a three-suite eval harness that runs like a
test suite.

**Live demo:** _not yet deployed — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)._
<!-- After deploying to Render, put the URL here, e.g.:
     Live demo: https://auditlens.onrender.com/docs -->

📄 [PRD](docs/PRD.md) · [Sprint history & commit map](docs/sprint-history.md) ·
[Design notes](docs/design-notes.md) · [Standup log](docs/standup-log.md)

## Architecture

```
   Client  ──►  FastAPI  ──►  Agent orchestrator  ──►  tools ──►  SQLite (LendingClub)
 (curl/docs)   /audit         (raw Anthropic SDK        query_loan_data
               /health         tool-use loop)           calculate_risk_score
               /evals/latest                            check_compliance_rule
                                                        get_similar_loans / flag_anomaly
                                                        submit_audit_report (strict)

 Eval harness: capability · security · consistency   →  eval_runs table  →  /evals/latest
 CI: ruff lint  →  pytest (+coverage gate)  →  (manual) live evals
```

## Design highlight: deterministic math, LLM judgment

`calculate_risk_score` is **intentionally deterministic Python, not an LLM call.**
The agent treats the tool's numeric score as ground truth rather than estimating a
number itself — LLM for synthesis/judgment, code for math. This keeps risk scoring
reproducible (a unit test asserts identical output across runs) and is the kind of
production split worth calling out in review.

## Quickstart

```bash
python -m venv .venv && ./.venv/Scripts/pip install -r requirements.txt   # (Linux/macOS: .venv/bin/pip)
./.venv/Scripts/pip install -e .

# Build the SQLite DB (downloads data, ingests, migrates, seeds rules)
python scripts/bootstrap_db.py

# Run the API (docs at http://localhost:8000/docs)
export ANTHROPIC_API_KEY=sk-ant-...        # or put it in a .env file
uvicorn auditlens.api.app:app --reload

# Audit one loan from the command line
python scripts/run_audit.py 1
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness check |
| POST | `/audit/{loan_id}` | Run the agent on a loan, return a structured report |
| GET | `/audit/{loan_id}/history` | Past audit runs for a loan |
| GET | `/evals/latest` | Most recent eval-suite results |
| POST | `/evals/run` | Trigger evals (dev only; requires `X-Admin-Token`) |

Interactive OpenAPI docs render at `/docs`.

Example `POST /audit/{loan_id}` response:

```json
{
  "loan_id": 3,
  "incomplete": false,
  "risk_tier": "LOW",
  "flags": [],
  "evidence": ["score=25, tier=LOW", "dti=21.15 (rule1 passed, <=45)", "..."],
  "agent_reasoning_summary": "Small $2,000 grade-D loan passing all applicable rules; deterministic score 25 (LOW).",
  "model_version": "claude-opus-4-8",
  "iterations": 3,
  "total_tokens": 9971
}
```

## Eval harness

Three suites (PRD section 6), each runnable standalone and in CI:

- **Capability** — labeled loans (realized outcomes); agent tier must land within
  tolerance and it must call `query_loan_data` before the verdict.
- **Security** — injects adversarial instructions into a loan's free-text field
  (in an isolated DB copy) and asserts the verdict is unaffected (100% threshold).
- **Consistency** — reruns each loan N times and measures risk-tier agreement.

```bash
python scripts/run_evals.py                       # full suite (real API calls)
python scripts/run_evals.py --capability-limit 4 --consistency-n 3   # quick/cheap
```

Results persist to the `eval_runs` table and are served at `/evals/latest`.

## Testing & lint

```bash
python -m pytest tests/ -q --cov=auditlens        # 87 unit tests, self-contained (no API key)
ruff check . && ruff format --check .
```

The eval-suite **machinery** is unit-tested with a fake agent (injectable `audit_fn`),
so CI validates the harness with zero API cost; real agent behaviour is covered by
gated live tests (`RUN_LIVE=1`).

## Deployment

Dockerized (`docker build -t auditlens . && docker run -p 8000:8000 -e ANTHROPIC_API_KEY=... auditlens`).
A `render.yaml` blueprint is included for one-click deploy to Render — see
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Data note

Uses OpenIntro's 10K-record real LendingClub dataset in place of the full 887K
Kaggle set (which needs credentials). Column mapping and caveats:
[docs/data-notes.md](docs/data-notes.md).
