"""
NovaRetail — Database Session Management

CONCEPT: Engine vs. Session
  - Engine: Manages the connection pool to PostgreSQL (created once at startup).
  - Session: Represents a single unit of work / transaction for one HTTP request.
    Every API request gets its own Session via `get_db()`, and it is guaranteed
    to close in the `finally:` block even if an error occurs.
"""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,   # Verify connections are alive before using them
    pool_size=10,
    max_overflow=20,
    echo=False,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
