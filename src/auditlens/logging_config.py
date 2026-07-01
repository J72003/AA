"""Structured JSON logging (AL-203 tool-call tracing, AL-405 request logging).

JSON output so audit runs are machine-parseable in production, not just
readable locally.
"""

import logging

import structlog


def configure_logging(level: str = "INFO") -> structlog.stdlib.BoundLogger:
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(format="%(message)s", level=numeric_level)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        cache_logger_on_first_use=True,
    )
    return structlog.get_logger("auditlens")


logger = structlog.get_logger("auditlens")
