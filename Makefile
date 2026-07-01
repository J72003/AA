# AuditLens developer tasks.
# On Windows, run these via `make` (Git Bash / MSYS) or invoke the underlying
# python command directly.

PY ?= ./.venv/Scripts/python.exe

.PHONY: test test-cov eval eval-quick migrate seed ingest audit

test:
	$(PY) -m pytest tests/ -q

test-cov:
	$(PY) -m pytest tests/ -q --cov=auditlens --cov-report=term-missing

# Full eval harness (real API calls across all three suites).
eval:
	$(PY) scripts/run_evals.py

# Cheap subset for a quick end-to-end demo.
eval-quick:
	$(PY) scripts/run_evals.py --capability-limit 4 --consistency-n 3

ingest:
	$(PY) src/auditlens/db/ingest.py

migrate:
	$(PY) src/auditlens/db/migrate.py

seed:
	$(PY) src/auditlens/db/seed_rules.py

# Audit a single loan: make audit LOAN=123
audit:
	$(PY) scripts/run_audit.py $(LOAN)
