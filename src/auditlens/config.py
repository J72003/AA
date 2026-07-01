import os

from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.environ.get("AUDITLENS_DB_PATH", "data/auditlens.db")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
# Defaults to the most capable Opus model; override via AUDITLENS_MODEL (e.g.
# claude-sonnet-5 or claude-haiku-4-5) to trade capability for cost/latency,
# which matters most during repeated eval runs (Epic 3).
MODEL = os.environ.get("AUDITLENS_MODEL", "claude-opus-4-8")
