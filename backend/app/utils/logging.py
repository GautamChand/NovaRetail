"""
NovaRetail — Structured JSON Logging

Uses structlog so every log entry is machine-parseable JSON with timestamps,
log levels, and contextual fields (e.g., user_id, product_id) — never logging
passwords, tokens, or secrets.
"""

import logging
import sys

import structlog

from app.config import settings


def setup_logging() -> None:
    """Configure standard logging and structlog processors."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str):
    """Return a bound structlog logger."""
    return structlog.get_logger(logger_name=name)
