# Sprint history

Solo delivery run against [PRD.md](PRD.md), built sprint by sprint (Epic 1 → 5),
one commit per story. This file makes the process legible: sprint goals, what was
actually completed vs. planned, story-to-commit traceability, and a short retro
each sprint.

> Elapsed time compressed well below team estimates (solo dev + Claude Code as a
> pair). Story points are kept as written in the PRD for planning realism.

## Story → commit traceability

| Story | Commit | Notes |
|---|---|---|
| — (scaffold) | `74162b9`, `86ee1e2` | Project layout + real LendingClub data ingest |
| AL-101 | `9fe3f42` | audit_reports + compliance_rules migration |
| AL-102 | `bbea113` | query_loan_data (parameterized SQL) |
| AL-103 | `fcc2feb` | deterministic calculate_risk_score |
| AL-104 | `c61ea27` | 8 seeded compliance rules + check_compliance_rule |
| Epic 1 close | `57c5935` | coverage raised to 88% |
| AL-203 / AL-405 | `c4216dc` | structured JSON logging; schemas + remaining tools |
| AL-201 / AL-202 / AL-204 | `d2e3c40` | raw-SDK tool-use loop, strict submit, caps |
| AL-304 (schema) | `844ddb0` | eval_runs table |
| AL-301 / AL-302 / AL-303 | `91f3365` | capability / security / consistency suites |
| AL-304 | `9499314` | eval runner, persistence, `make eval` |
| AL-401 / AL-405 | `19114bb` | FastAPI service + request logging |
| AL-403 | `0f39c7d` | Dockerfile + DB bootstrap |
| AL-402 | `270486d` | ruff + GitHub Actions CI |
| AL-404 | `66e3470` | render.yaml + README/badge |

---

## Sprint 1 — Data & Tool Foundation (Epic 1, 13 pts)

**Goal:** all tools unit-testable in isolation, no LLM dependency required.

**Completed:** AL-101–104 + data ingest. Velocity: 13/13 planned points, plus
unplanned data-ingest work (see retro).

**Retro.** The PRD assumed an existing 887K-record LendingClub SQLite DB from a
prior project; it wasn't present, and the full Kaggle set needs credentials that
weren't available. Re-scoped mid-sprint to ingest OpenIntro's 10K real-record
LendingClub CSV instead, with a documented column mapping ([data-notes.md](data-notes.md)).
Real data, smaller volume, swappable later — the `loans` schema and tools are
written against PRD field names, not the source. Lesson: verify assumed inputs
exist before committing to a plan; surface the substitution loudly rather than
silently faking data.

## Sprint 2 — Agent Orchestration (Epic 2, 19 pts)

**Goal:** run one loan through the full agent loop end-to-end from the CLI and get
a valid structured report.

**Completed:** AL-201–204. Verified live: loans 1 and 3 each ran
query_loan_data → calculate_risk_score → check_compliance_rule → submit_audit_report
in ~16s.

**Retro.** Chose a manual tool-use loop over the SDK's tool-runner to keep the
protocol explicit (the PRD's stated learning goal). For guaranteed-schema output
(AL-202) I used a terminal `submit_audit_report` tool with `strict: true` plus
Pydantic validation with bounded retry — a stronger guarantee than prompt-and-parse
while still satisfying "Pydantic + retry." Kept the agent module out of the coverage
gate since it can't be meaningfully unit-tested without the LLM.

## Sprint 3 — Eval Harness (Epic 3, 16 pts)

**Goal:** `make eval` runs all three suites and produces a pass/fail report.

**Completed:** AL-301–304 (HTTP `/evals/latest` route deferred to Epic 4 where the
FastAPI app lives; persistence layer done here). Live `eval-quick` scored
capability 100% / security 100% / consistency 100% → OVERALL PASS.

**Retro.** The key design move: every suite takes an injectable `audit_fn`, so the
harness machinery (scoring, aggregation, injection isolation, persistence) is fully
unit-tested with fake agents at zero API cost — real behaviour is covered by gated
live tests. The security suite injects into an isolated temp-DB copy so the real
data is never mutated. Capability labels are derived from realized loan outcomes
with a one-tier tolerance, which keeps the pass rate honest rather than rigged.

## Sprint 4 — API, CI/CD & Deployment (Epic 4, 18 pts)

**Goal:** live at a public URL with a green CI badge.

**Completed (code):** AL-401–405. FastAPI service (verified via uvicorn), ruff
clean, GitHub Actions CI with a coverage gate, Dockerfile + self-contained
bootstrap, render.yaml + deployment docs.

**Deferred to the operator (external accounts):** pushing to GitHub (activates CI
+ badge) and deploying to Render (public URL) — both documented in
[DEPLOYMENT.md](DEPLOYMENT.md). Docker image not built in the dev environment (no
Docker available); runtime path verified via uvicorn instead.

**Retro.** Made a deliberate cost call on "evals in CI": per-push CI runs the eval
**machinery** (mock-based unit tests) for free, while live evals are a manual
`workflow_dispatch` job gated behind the API-key secret. Running real LLM evals on
every commit would be slow and expensive for no added signal on most pushes.

## Sprint 5 — Documentation & Portfolio Packaging (Epic 5, 6 pts)

**Goal:** a stranger can understand and trust the project in 5 minutes.

**Completed:** README (architecture, endpoints, design note, badge), this sprint
history, [design-notes.md](design-notes.md), [standup-log.md](standup-log.md), and
the PRD checked in at [PRD.md](PRD.md).
