"""
NovaRetail — Order Models (Sales Orders, Purchase Orders, Supplier Deliveries)
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, Text,
    Numeric, Index,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


class SalesOrder(Base):
    """Sales order header — represents one customer order."""
    __tablename__ = "sales_orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    order_date = Column(Date, nullable=False, index=True)
    status = Column(String(20), default="pending", nullable=False)
    total_amount = Column(Numeric(14, 2), default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="sales_orders")
    warehouse = relationship("Warehouse")
    items = relationship("SalesOrderItem", back_populates="sales_order", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_sales_orders_date_status", "order_date", "status"),
    )

    def __repr__(self) -> str:
        return f"<SalesOrder(id={self.id}, date={self.order_date}, status='{self.status}')>"


class SalesOrderItem(Base):
    """Line item in a sales order — one product sold."""
    __tablename__ = "sales_order_items"

    id = Column(Integer, primary_key=True, index=True)
    sales_order_id = Column(Integer, ForeignKey("sales_orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    discount = Column(Numeric(5, 2), default=0, nullable=False)
    line_total = Column(Numeric(14, 2), nullable=False)

    sales_order = relationship("SalesOrder", back_populates="items")
    product = relationship("Product", back_populates="sales_order_items")

    __table_args__ = (
        Index("ix_sales_items_product", "product_id"),
    )

    def __repr__(self) -> str:
        return f"<SalesOrderItem(order={self.sales_order_id}, product={self.product_id}, qty={self.quantity})>"


class PurchaseOrder(Base):
    """Purchase order header — represents an order placed to a supplier."""
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    order_date = Column(Date, nullable=False, index=True)
    expected_delivery = Column(Date, nullable=True)
    status = Column(String(20), default="pending", nullable=False)
    total_amount = Column(Numeric(14, 2), default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    warehouse = relationship("Warehouse")
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")
    deliveries = relationship("SupplierDelivery", back_populates="purchase_order")

    def __repr__(self) -> str:
        return f"<PurchaseOrder(id={self.id}, supplier={self.supplier_id}, status='{self.status}')>"


class PurchaseOrderItem(Base):
    """Line item in a purchase order — one product ordered from a supplier."""
    __tablename__ = "purchase_order_items"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    line_total = Column(Numeric(14, 2), nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="items")
    product = relationship("Product", back_populates="purchase_order_items")

    def __repr__(self) -> str:
        return f"<PurchaseOrderItem(order={self.purchase_order_id}, product={self.product_id}, qty={self.quantity})>"


class SupplierDelivery(Base):
    """Tracks actual vs. expected delivery performance for a purchase order."""
    __tablename__ = "supplier_deliveries"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    delivery_date = Column(Date, nullable=False)
    expected_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="deliveries")
    supplier = relationship("Supplier", back_populates="supplier_deliveries")

    __table_args__ = (
        Index("ix_supplier_deliveries_supplier", "supplier_id"),
    )

    def __repr__(self) -> str:
        return f"<SupplierDelivery(po={self.purchase_order_id}, supplier={self.supplier_id}, status='{self.status}')>"
