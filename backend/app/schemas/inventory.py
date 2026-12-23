"""
NovaRetail — Inventory Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class InventoryResponse(BaseModel):
    """Inventory level for a product at a warehouse."""
    id: int
    product_id: int
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    warehouse_id: int
    warehouse_name: Optional[str] = None
    quantity_on_hand: int
    quantity_reserved: int
    quantity_available: int
    reorder_point: int
    safety_stock: int
    last_updated: datetime

    model_config = {"from_attributes": True}


class InventoryAdjustment(BaseModel):
    """Request schema for manual inventory adjustment."""
    product_id: int
    warehouse_id: int
    quantity_change: int = Field(description="Positive to add, negative to remove")
    reason: str = Field(min_length=1, max_length=500)


class StockMovementResponse(BaseModel):
    """Stock movement audit trail entry."""
    id: int
    product_id: int
    product_name: Optional[str] = None
    warehouse_id: int
    warehouse_name: Optional[str] = None
    movement_type: str
    quantity: int
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
