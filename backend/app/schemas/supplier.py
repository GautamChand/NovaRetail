"""
NovaRetail — Supplier Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SupplierCreate(BaseModel):
    """Request schema for creating a supplier."""
    name: str = Field(min_length=1, max_length=255)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int = Field(default=7, ge=1, le=365)


class SupplierUpdate(BaseModel):
    """Request schema for updating a supplier."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: Optional[int] = Field(default=None, ge=1, le=365)
    is_active: Optional[bool] = None


class SupplierResponse(BaseModel):
    """Supplier data in API responses."""
    id: int
    name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int
    rating: float
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductSupplierCreate(BaseModel):
    """Link a supplier to a product."""
    product_id: int
    supplier_id: int
    supply_price: float = Field(gt=0)
    is_primary: bool = False
    lead_time_days: Optional[int] = Field(default=None, ge=1)


class ProductSupplierResponse(BaseModel):
    """Product-supplier relationship data."""
    id: int
    product_id: int
    supplier_id: int
    supplier_name: Optional[str] = None
    supply_price: float
    is_primary: bool
    lead_time_days: Optional[int] = None

    model_config = {"from_attributes": True}
