"""
NovaRetail — Inventory API Routes
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.deps import get_current_user, require_admin_or_manager
from app.models.user import User
from app.schemas.inventory import InventoryAdjustment
from app.schemas.common import ApiResponse, PaginatedResponse, PaginationMeta
from app.services.inventory_service import InventoryService
from app.utils.exceptions import NotFoundException, ValidationException

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("", response_model=PaginatedResponse, summary="List inventory levels")
async def list_inventory(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    warehouse_id: Optional[int] = None,
    low_stock_only: bool = False,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List current inventory levels across products and warehouses."""
    items, total = InventoryService(db).list_inventory(
        page=page, page_size=page_size,
        warehouse_id=warehouse_id, low_stock_only=low_stock_only,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[i.model_dump() for i in items],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )


@router.get(
    "/product/{product_id}",
    response_model=ApiResponse,
    summary="Get product inventory across warehouses",
)
async def get_product_inventory(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get inventory levels for a specific product across all warehouses."""
    try:
        items = InventoryService(db).get_product_inventory(product_id)
        return ApiResponse(status="success", data=[i.model_dump() for i in items])
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.post("/adjust", response_model=ApiResponse, summary="Adjust inventory manually")
async def adjust_inventory(
    adjustment: InventoryAdjustment,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin_or_manager),
):
    """Make a manual inventory adjustment with audit trail. **Admin or Inventory Manager.**"""
    try:
        result = InventoryService(db).adjust_inventory(adjustment)
        return ApiResponse(status="success", data=result.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.get("/movements", response_model=PaginatedResponse, summary="List stock movements")
async def list_stock_movements(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    product_id: Optional[int] = None,
    warehouse_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List stock movement audit trail."""
    movements, total = InventoryService(db).list_stock_movements(
        product_id=product_id, warehouse_id=warehouse_id,
        page=page, page_size=page_size,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[m.model_dump() for m in movements],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )
