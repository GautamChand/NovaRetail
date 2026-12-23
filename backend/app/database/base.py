"""
NovaRetail — SQLAlchemy Declarative Base

All ORM models inherit from `Base`. This lets SQLAlchemy track every
table definition in `Base.metadata`, which Alembic reads to auto-generate
database migrations.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass
