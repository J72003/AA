import os

from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.environ.get("AUDITLENS_DB_PATH", "data/auditlens.db")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
