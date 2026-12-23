"""
NovaRetail — Supplier API Routes
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.deps import get_current_user, require_admin
from app.models.user import User
from app.schemas.supplier import (
    SupplierCreate, SupplierUpdate, ProductSupplierCreate,
)
from app.schemas.common import ApiResponse, PaginatedResponse, PaginationMeta
from app.services.supplier_service import SupplierService
from app.utils.exceptions import NotFoundException, AlreadyExistsException

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.get("", response_model=PaginatedResponse, summary="List suppliers")
async def list_suppliers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List all suppliers with pagination."""
    suppliers, total = SupplierService(db).list_suppliers(
        page=page, page_size=page_size, is_active=is_active,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[s.model_dump() for s in suppliers],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )


@router.get("/{supplier_id}", response_model=ApiResponse, summary="Get supplier details")
async def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get details for a specific supplier."""
    try:
        supplier = SupplierService(db).get_supplier(supplier_id)
        return ApiResponse(status="success", data=supplier.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.post(
    "",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a supplier",
)
async def create_supplier(
    data: SupplierCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Create a new supplier. **Admin only.**"""
    supplier = SupplierService(db).create_supplier(data)
    return ApiResponse(status="success", data=supplier.model_dump())


@router.put("/{supplier_id}", response_model=ApiResponse, summary="Update a supplier")
async def update_supplier(
    supplier_id: int,
    data: SupplierUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Update an existing supplier. **Admin only.**"""
    try:
        supplier = SupplierService(db).update_supplier(supplier_id, data)
        return ApiResponse(status="success", data=supplier.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.get(
    "/{supplier_id}/products",
    response_model=ApiResponse,
    summary="Get products supplied by this supplier",
)
async def get_supplier_products(
    supplier_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get all products linked to a supplier."""
    try:
        items = SupplierService(db).get_supplier_products(supplier_id)
        return ApiResponse(status="success", data=[r.model_dump() for r in items])
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.post(
    "/link-product",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Link a supplier to a product",
)
async def link_product_supplier(
    data: ProductSupplierCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Link a supplier to a product (many-to-many). **Admin only.**"""
    try:
        result = SupplierService(db).link_product_supplier(data)
        return ApiResponse(status="success", data=result.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except AlreadyExistsException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
