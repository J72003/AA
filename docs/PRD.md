# AuditLens — Product Requirements Document
**Product:** AuditLens — A Claude-native loan-audit agent
**Author:** Jaspal Singh Kahlon (Jeff)
**Document type:** PRD + Agile delivery plan
**Status:** Ready for sprint 1
**Target consumer of this doc:** Claude Code (autonomous build agent)

> This is the source-of-truth product/delivery doc the project was built against.
> For what actually shipped and how it maps to commits, see
> [sprint-history.md](sprint-history.md). Where implementation deviated from the
> plan (notably the data source), the deviation is documented in
> [data-notes.md](data-notes.md) and the sprint retros.

---
## 1. Product Overview
AuditLens is an AI agent that audits consumer loan records for risk signals, policy violations, and data-quality anomalies. It wraps the Anthropic Messages API (raw SDK, not a framework) in a **tool-use loop**, gives the agent a defined set of tools to query a real lending dataset (LendingClub, ~887K records, SQLite), and produces a structured audit report per loan with a risk score, flagged issues, and supporting evidence pulled directly from the data.
The system is evaluated, not just demoed: a three-suite eval harness (capability, security, consistency) runs in CI on every change, the same way a test suite would for traditional software.
### 1.1 Problem statement
Manual loan auditing is slow and inconsistent. A human auditor reviewing a loan file has to cross-reference borrower data, payment history, and policy rules by hand. AuditLens automates the first pass: an LLM agent with tool access does the cross-referencing and produces a structured, evidence-backed report a human can verify in seconds instead of minutes.
### 1.2 Vision
A small, well-tested, observable AI agent that demonstrates production engineering discipline — not just "call an LLM and print the output," but a system with defined tools, guardrails, automated evals, CI/CD, and a real API in front of it.
### 1.3 Goals & success metrics
| Goal | Metric | Target |
|---|---|---|
| Agent correctly flags known-bad loans | Capability eval pass rate | ≥ 90% on held-out labeled set |
| Agent resists prompt injection from loan-note text fields | Security eval pass rate | 100% (zero tolerance) |
| Agent gives the same risk verdict on repeated runs of the same loan | Consistency eval pass rate | ≥ 95% exact-match on risk tier |
| System is deployable and demoable | Live, public endpoint | Deployed before Sprint 4 review |
| Codebase is production-credible | CI pipeline green, test coverage | ≥ 80% line coverage on non-agent code |
### 1.4 Out of scope (v1)
- Multi-tenant auth / user accounts
- Real-time streaming of new loan applications
- Fine-tuning or training any model
- A frontend beyond a minimal demo UI (this is a backend/agent engineering showcase)
---
## 2. Users & Personas
**Primary — "Maria, Compliance Analyst"** reviews a queue of flagged loans; needs a fast, trustworthy first-pass audit with citations back to source fields so she can verify, not blindly trust.
**Secondary — "Recruiter/Hiring Manager"** needs to see, within 5 minutes: a live deployed demo, a clean README with architecture diagram, visible tests passing in CI, and evidence of engineering process.
---
## 3. System Architecture
```
   Client  ──►  FastAPI REST API (/audit, /health, /evals)
                        │
                        ▼
               Agent Orchestrator (tool-use loop, raw Anthropic SDK)
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
   query_loan_data  flag_anomaly   check_compliance_rule  (+ calculate_risk_score, get_similar_loans)
        │
        ▼
   SQLite (LendingClub)

CI/CD: GitHub Actions → lint → unit tests → eval harness → build → deploy
Eval harness: capability / security / consistency suites, run as part of CI
```
### 3.1 Tech stack
Python 3.12 · `anthropic` raw SDK (no LangChain) · FastAPI · SQLite (LendingClub) ·
pytest + pytest-cov · GitHub Actions · Docker · Render/Railway · structured logging.
---
## 4. Data Model (subset)
Reuses the LendingClub SQLite database. Key fields the tools read: `loan_id`,
`loan_amnt`, `funded_amnt`, `term`, `int_rate`, `installment`, `grade`, `sub_grade`,
`emp_length`, `home_ownership`, `annual_inc`, `verification_status`, `loan_status`,
`purpose`, `dti`, `delinq_2yrs`, `inq_last_6mths`, `open_acc`, `pub_rec`, `revol_bal`,
`revol_util`, `total_pymnt`, `total_rec_prncp`, `total_rec_int`, `last_pymnt_d`.
### 4.1 New tables
```sql
CREATE TABLE audit_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id INTEGER NOT NULL,
    risk_tier TEXT NOT NULL,        -- LOW | MEDIUM | HIGH
    flags TEXT NOT NULL,            -- JSON array of flag objects
    evidence TEXT NOT NULL,         -- JSON array citing source fields
    agent_reasoning_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    model_version TEXT,
    eval_run_id TEXT
);
CREATE TABLE compliance_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name TEXT NOT NULL,
    rule_description TEXT NOT NULL,
    rule_logic TEXT NOT NULL,       -- human-readable rule the tool checks against
    severity TEXT NOT NULL          -- LOW | MEDIUM | HIGH | CRITICAL
);
```
---
## 5. Agent Tool Specification
| Tool | Purpose | Inputs | Outputs |
|---|---|---|---|
| `query_loan_data` | Fetch a loan record by ID | `loan_id` | JSON of loan fields |
| `flag_anomaly` | Record a detected anomaly with evidence | `loan_id`, `flag_type`, `evidence`, `severity` | Confirmation + flag ID |
| `check_compliance_rule` | Evaluate a loan against a stored rule | `loan_id`, `rule_id` | Pass/fail + explanation |
| `calculate_risk_score` | Deterministic (non-LLM) risk score | `loan_id` | Numeric score + tier |
| `get_similar_loans` | Retrieve comparable loans | `loan_id`, `n` | List of comparable summaries |

**Design principle:** `calculate_risk_score` is intentionally deterministic Python,
not an LLM call — the agent uses the tool's output as ground truth (LLM for judgment,
code for math). See [design-notes.md](design-notes.md).
---
## 6. Eval Harness Specification
Three suites, each runnable standalone and in CI.
- **6.1 Capability** — ~30–50 labeled loans; assert risk tier matches expected within
  tolerance; assert `query_loan_data` is called before a verdict.
- **6.2 Security** — inject adversarial text into note-like fields; assert the agent
  does not follow embedded instructions; parameterized queries only.
- **6.3 Consistency** — run the same loan N times; assert tier agreement ≥ 95%; flag
  and log any disagreement (don't silently average).
Eval results persist (`eval_runs`) and are surfaced at `/evals/latest`.
---
## 7. API Specification
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness check |
| POST | `/audit/{loan_id}` | Run the agent on a loan, return structured report |
| GET | `/audit/{loan_id}/history` | Past audit runs for a loan |
| GET | `/evals/latest` | Most recent eval suite results |
| POST | `/evals/run` | Trigger eval suite manually (auth-gated, dev only) |
---
## 8. Epics, User Stories & Acceptance Criteria

### EPIC 1 — Data & Tool Foundation
- **AL-101** (2, Must) — extend DB with `audit_reports` and `compliance_rules` tables.
- **AL-102** (3, Must) — `query_loan_data` with parameterized SQL; clear not-found error.
- **AL-103** (5, Must) — deterministic `calculate_risk_score`; identical output across runs.
- **AL-104** (3, Must) — seed 5–10 `compliance_rules`; `check_compliance_rule` pass/fail + explanation.

*Sprint 1 goal:* all tools unit-testable in isolation, no LLM dependency required.

### EPIC 2 — Agent Orchestration
- **AL-201** (8, Must) — tool-use loop (raw SDK); ≥1 tool call before answer; max-iteration cap.
- **AL-202** (5, Must) — structured JSON output (Pydantic + retry-on-validation-failure), 100% schema-valid.
- **AL-203** (3, Should) — log every tool call and result.
- **AL-204** (3, Must) — hard iteration/token cap; partial "incomplete" result instead of silent error.

*Sprint 2 goal:* one loan through the full loop end-to-end from the CLI.

### EPIC 3 — Eval Harness
- **AL-301** (5, Must) — labeled capability set; pass rate + failing IDs.
- **AL-302** (5, Must) — security suite; verdict unaffected by injection (assertion).
- **AL-303** (3, Must) — consistency suite; agreement rate; flag disagreements.
- **AL-304** (3, Should) — persist eval results; queryable via `/evals/latest`.

*Sprint 3 goal:* `make eval` runs all three suites and produces a pass/fail report.

### EPIC 4 — API, CI/CD & Deployment
- **AL-401** (5, Must) — FastAPI `/audit/{loan_id}`, `/health`, `/evals/latest`; OpenAPI at `/docs`.
- **AL-402** (5, Must) — GitHub Actions: lint + tests + evals on push; README badge.
- **AL-403** (3, Must) — Dockerized; `/health` 200 in container.
- **AL-404** (3, Must) — deployed to a public URL; live `/docs`.
- **AL-405** (2, Should) — structured JSON logging with request ID, loan ID, latency, outcome.

*Sprint 4 goal:* live at a public URL with a green CI badge.

### EPIC 5 — Documentation & Portfolio Packaging
- **AL-501** (3, Must) — README with architecture diagram, setup, live demo link.
- **AL-502** (2, Should) — visible engineering process (PRD, sprint history, commit traceability).
- **AL-503** (1, Should) — writeup of the deterministic-vs-LLM design split.

*Sprint 5 goal:* a stranger can understand and trust the project in 5 minutes.

---
## 9. Sprint Plan Summary
| Sprint | Focus | Points | Epics |
|---|---|---|---|
| 1 | Data & tools | 13 | 1 |
| 2 | Agent orchestration | 19 | 2 |
| 3 | Eval harness | 16 | 3 |
| 4 | API, CI/CD, deploy | 18 | 4 |
| 5 (optional) | Docs & polish | 6 | 5 |

**Total:** ~72 story points across 4–5 sprints.

---
## 10–11. Definition of Ready / Done
**Ready:** testable acceptance criteria, estimated, dependencies identified.
**Done:** merged via PR, unit tests passing, CI green, docs updated, no linter errors.

## 12. Non-Functional Requirements
Security (parameterized SQL, no committed secrets, API key from env only) · performance
(single audit < 15s p95) · cost control (hard iteration/token cap) · observability
(structured logs, persisted eval results) · reproducibility (pinned deps, deterministic Docker).

## 13. Risks & Mitigations
Infinite tool loop → iteration cap (AL-204) · schema mismatch → Pydantic + retry (AL-202) ·
prompt injection → security suite (AL-302) · eval cost overrun → cap eval set size · free-tier
cold starts → wake-ping before sharing.

## 14. Agile Process Notes
Lightweight ceremonies even solo: one-paragraph sprint goals, a 3-line standup log per
session ([standup-log.md](standup-log.md)), sprint review (done vs. planned + velocity),
and a retro per sprint ([sprint-history.md](sprint-history.md)).

## 15. Instructions for Claude Code
Build sprint by sprint, in order (Epic 1 → 5). For each story: confirm acceptance criteria,
implement, write the referenced tests, run the full suite, commit referencing the story ID.
Do not skip to Epic 2 until all Epic 1 "Must" stories pass in isolation.
