FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt setup.cfg pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# Install the package itself.
COPY src ./src
COPY scripts ./scripts
RUN pip install --no-cache-dir -e .

ENV AUDITLENS_DB_PATH=/app/data/auditlens.db \
    PYTHONUNBUFFERED=1

EXPOSE 8000

# Build the DB on first start (downloads data, ingests, migrates, seeds), then
# launch the API. Render/Railway inject $PORT; default to 8000 locally.
CMD ["sh", "-c", "python scripts/bootstrap_db.py && uvicorn auditlens.api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
