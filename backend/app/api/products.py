"""
NovaRetail — Product & Category API Routes
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.deps import get_current_user, require_admin
from app.models.user import User
from app.schemas.product import (
    ProductCreate, ProductUpdate,
    CategoryCreate, CategoryUpdate,
)
from app.schemas.common import ApiResponse, PaginatedResponse, PaginationMeta
from app.services.product_service import ProductService
from app.utils.exceptions import NotFoundException, AlreadyExistsException

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/categories", response_model=ApiResponse, summary="List all categories")
async def list_categories(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get all product categories."""
    categories = ProductService(db).list_categories()
    return ApiResponse(status="success", data=[c.model_dump() for c in categories])


@router.post(
    "/categories",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a category",
)
async def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Create a new product category. **Admin only.**"""
    try:
        category = ProductService(db).create_category(data)
        return ApiResponse(status="success", data=category.model_dump())
    except AlreadyExistsException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.put("/categories/{category_id}", response_model=ApiResponse, summary="Update a category")
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Update a product category. **Admin only.**"""
    try:
        category = ProductService(db).update_category(category_id, data)
        return ApiResponse(status="success", data=category.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.get("", response_model=PaginatedResponse, summary="List products")
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List products with pagination and optional filtering."""
    products, total = ProductService(db).list_products(
        page=page, page_size=page_size,
        category_id=category_id, is_active=is_active, search=search,
    )
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        status="success",
        data=[p.model_dump() for p in products],
        meta=PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages),
    )


@router.get("/{product_id}", response_model=ApiResponse, summary="Get product details")
async def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get extended product details including inventory and primary supplier."""
    try:
        product = ProductService(db).get_product_detail(product_id)
        return ApiResponse(status="success", data=product.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.post(
    "",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product",
)
async def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Create a new product. **Admin only.**"""
    try:
        product = ProductService(db).create_product(data)
        return ApiResponse(status="success", data=product.model_dump())
    except AlreadyExistsException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.put("/{product_id}", response_model=ApiResponse, summary="Update a product")
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Update an existing product. **Admin only.**"""
    try:
        product = ProductService(db).update_product(product_id, data)
        return ApiResponse(status="success", data=product.model_dump())
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)


@router.delete("/{product_id}", response_model=ApiResponse, summary="Deactivate a product")
async def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """Soft-delete a product (set is_active=False). **Admin only.**"""
    try:
        ProductService(db).delete_product(product_id)
        return ApiResponse(status="success", message="Product deactivated")
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
