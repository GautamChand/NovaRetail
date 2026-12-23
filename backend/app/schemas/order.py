"""
NovaRetail — Order Schemas (Sales Orders & Purchase Orders)
"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class SalesOrderItemCreate(BaseModel):
    """Line item when creating a sales order."""
    product_id: int
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)
    discount: float = Field(default=0, ge=0, le=100)


class SalesOrderCreate(BaseModel):
    """Request schema for creating a sales order."""
    customer_id: int
    warehouse_id: int
    order_date: date
    items: list[SalesOrderItemCreate] = Field(min_length=1)


class SalesOrderItemResponse(BaseModel):
    """Sales order line item in API responses."""
    id: int
    product_id: int
    product_name: Optional[str] = None
    quantity: int
    unit_price: float
    discount: float
    line_total: float

    model_config = {"from_attributes": True}


class SalesOrderResponse(BaseModel):
    """Sales order header in API responses."""
    id: int
    customer_id: int
    customer_name: Optional[str] = None
    warehouse_id: int
    warehouse_name: Optional[str] = None
    order_date: date
    status: str
    total_amount: float
    items: list[SalesOrderItemResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class PurchaseOrderItemCreate(BaseModel):
    """Line item when creating a purchase order."""
    product_id: int
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)


class PurchaseOrderCreate(BaseModel):
    """Request schema for creating a purchase order."""
    supplier_id: int
    warehouse_id: int
    order_date: date
    expected_delivery: Optional[date] = None
    items: list[PurchaseOrderItemCreate] = Field(min_length=1)


class PurchaseOrderItemResponse(BaseModel):
    """Purchase order line item in API responses."""
    id: int
    product_id: int
    product_name: Optional[str] = None
    quantity: int
    unit_price: float
    line_total: float

    model_config = {"from_attributes": True}


class PurchaseOrderResponse(BaseModel):
    """Purchase order header in API responses."""
    id: int
    supplier_id: int
    supplier_name: Optional[str] = None
    warehouse_id: int
    warehouse_name: Optional[str] = None
    order_date: date
    expected_delivery: Optional[date] = None
    status: str
    total_amount: float
    items: list[PurchaseOrderItemResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}
