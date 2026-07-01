# Standup log

Lightweight self-standup — 3 lines per work session (did / next / blockers), per
PRD section 14. High-signal, low-cost artifact of the process.

---

**Session 1 — Sprint 1 (Epic 1)**
- Did: scaffolded the project; re-scoped the data source (assumed Kaggle DB absent) to real OpenIntro LendingClub data; built the migration + all four tools (query, risk score, compliance) with unit tests to 88% coverage.
- Next: agent orchestration loop (Epic 2).
- Blockers: none open. Flagged the data substitution in docs/data-notes.md.

**Session 2 — Sprint 2 (Epic 2)**
- Did: built the raw-SDK manual tool-use loop with strict terminal submit + Pydantic retry, iteration/token caps, and JSON tool-call logging; verified one loan end-to-end live (~16s).
- Next: eval harness (Epic 3).
- Blockers: none. Noted the exposed API key should be rotated (kept per user request).

**Session 3 — Sprint 3 (Epic 3)**
- Did: built capability/security/consistency suites with an injectable audit_fn, eval_runs persistence, runner, and `make eval`; live eval-quick scored 100%/100%/100% → PASS.
- Next: API + CI/CD + deploy (Epic 4).
- Blockers: none.

**Session 4 — Sprint 4 (Epic 4)**
- Did: FastAPI service (all endpoints, request logging, /docs), audit persistence, ruff clean, GitHub Actions CI with coverage gate, Dockerfile + bootstrap, render.yaml + deploy docs.
- Next: docs/portfolio polish (Epic 5), then hand off GitHub push + Render deploy.
- Blockers: GitHub push and Render deploy require the operator's accounts; Docker not installed in the dev env (verified runtime via uvicorn instead).

**Session 5 — Sprint 5 (Epic 5)**
- Did: sprint history + story-to-commit map, deterministic-vs-LLM design writeup, this standup log, PRD checked into /docs, README polish.
- Next: operator to push to GitHub (activate CI + badge) and deploy to Render; then wire the live demo URL into the README.
- Blockers: none on the code side.
