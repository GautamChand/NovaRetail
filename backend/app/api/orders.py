"""
NovaRetail — Order API Routes (Sales Orders & Purchase Orders)
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.deps import get_current_user, require_admin_or_manager
from app.models.user import User
from app.schemas.order import SalesOrderCreate, PurchaseOrderCreate
from app.schemas.common import ApiResponse, PaginatedResponse, PaginationMeta
from app.services.order_service import OrderService
from app.utils.exceptions import NotFoundException, ValidationException

router = APIRouter(tags=["Orders"])


@router.get("/sales-orders", response_model=PaginatedResponse, summary="List sales orders")
async def list_sales_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List sales orders with pagination."""
    orders, total = OrderService(db).list_sales_orders(
        page=page, page_size=page_size, status=status_filter,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[o.model_dump() for o in orders],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )


@router.post(
    "/sales-orders",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a sales order",
)
async def create_sales_order(
    data: SalesOrderCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin_or_manager),
):
    """Create a new sales order. **Admin or Inventory Manager.**"""
    try:
        order = OrderService(db).create_sales_order(data)
        return ApiResponse(status="success", data=order.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.get("/purchase-orders", response_model=PaginatedResponse, summary="List purchase orders")
async def list_purchase_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    supplier_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin_or_manager),
):
    """List purchase orders. **Admin or Inventory Manager.**"""
    orders, total = OrderService(db).list_purchase_orders(
        page=page, page_size=page_size,
        status=status_filter, supplier_id=supplier_id,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[o.model_dump() for o in orders],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )


@router.post(
    "/purchase-orders",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a purchase order",
)
async def create_purchase_order(
    data: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin_or_manager),
):
    """Create a new purchase order. **Admin or Inventory Manager.**"""
    try:
        order = OrderService(db).create_purchase_order(data)
        return ApiResponse(status="success", data=order.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
