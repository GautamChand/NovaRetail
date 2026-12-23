"""
NovaRetail — Product & Category Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    """Request schema for creating a category."""
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryUpdate(BaseModel):
    """Request schema for updating a category."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryResponse(BaseModel):
    """Category data in API responses."""
    id: int
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductCreate(BaseModel):
    """Request schema for creating a product."""
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    category_id: int
    unit_price: float = Field(gt=0)
    cost_price: float = Field(gt=0)
    unit_of_measure: str = Field(default="unit", max_length=20)
    min_order_qty: int = Field(default=1, ge=1)


class ProductUpdate(BaseModel):
    """Request schema for updating a product."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    category_id: Optional[int] = None
    unit_price: Optional[float] = Field(default=None, gt=0)
    cost_price: Optional[float] = Field(default=None, gt=0)
    unit_of_measure: Optional[str] = None
    min_order_qty: Optional[int] = Field(default=None, ge=1)
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    """Product data in API responses."""
    id: int
    sku: str
    name: str
    description: Optional[str] = None
    category_id: int
    category_name: Optional[str] = None
    unit_price: float
    cost_price: float
    unit_of_measure: str
    min_order_qty: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductDetailResponse(BaseModel):
    """Extended product data combining product, inventory, supplier, and forecast fields."""
    id: int
    sku: str
    name: str
    description: Optional[str] = None
    category_id: int
    category_name: Optional[str] = None
    unit_price: float
    cost_price: float
    unit_of_measure: str
    min_order_qty: int
    is_active: bool
    total_stock: Optional[int] = None
    total_available: Optional[int] = None
    primary_supplier: Optional[str] = None
    lead_time_days: Optional[int] = None
    forecast_30d: Optional[float] = None
    reorder_point: Optional[int] = None
    safety_stock: Optional[int] = None
    stockout_risk: Optional[str] = None
    recommended_order_qty: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
