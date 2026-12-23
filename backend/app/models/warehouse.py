"""
NovaRetail — Warehouse Model
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, DateTime

from app.database.base import Base


class Warehouse(Base):
    """Physical warehouse location where inventory is stored."""
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    location = Column(String(255), nullable=True)
    capacity = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<Warehouse(id={self.id}, name='{self.name}')>"
