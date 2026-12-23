"""
NovaRetail — Inventory & Stock Movement Models

CONCEPT: Current State vs. Event Log (Inventory vs. StockMovement)
  1. `inventory` = CURRENT STATE (fast lookup for dashboards and risk scoring)
  2. `stock_movements` = EVENT LOG (audit trail of every stock change)
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text,
    UniqueConstraint, Index,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


class Inventory(Base):
    """Current inventory level for a product at a specific warehouse."""
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    quantity_on_hand = Column(Integer, default=0, nullable=False)
    quantity_reserved = Column(Integer, default=0, nullable=False)
    quantity_available = Column(Integer, default=0, nullable=False)
    reorder_point = Column(Integer, default=0, nullable=False)
    safety_stock = Column(Integer, default=0, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="inventory")
    warehouse = relationship("Warehouse")

    __table_args__ = (
        UniqueConstraint("product_id", "warehouse_id", name="uq_inventory_product_warehouse"),
        Index("ix_inventory_product_warehouse", "product_id", "warehouse_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<Inventory(product_id={self.product_id}, "
            f"warehouse_id={self.warehouse_id}, on_hand={self.quantity_on_hand})>"
        )


class StockMovement(Base):
    """Audit trail record of every inventory change."""
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    movement_type = Column(String(20), nullable=False)  # inbound, outbound, adjustment, transfer
    quantity = Column(Integer, nullable=False)
    reference_type = Column(String(50), nullable=True)
    reference_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="stock_movements")
    warehouse = relationship("Warehouse")

    __table_args__ = (
        Index("ix_stock_movements_product_time", "product_id", "created_at"),
        Index("ix_stock_movements_warehouse_time", "warehouse_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<StockMovement(product_id={self.product_id}, type='{self.movement_type}', qty={self.quantity})>"
