"""
NovaRetail — Customer Model
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship

from app.database.base import Base


class Customer(Base):
    """Customer who places sales orders (retail, wholesale, enterprise)."""
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    segment = Column(String(50), default="retail", nullable=False)
    region = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sales_orders = relationship("SalesOrder", back_populates="customer")

    def __repr__(self) -> str:
        return f"<Customer(id={self.id}, name='{self.name}', segment='{self.segment}')>"
