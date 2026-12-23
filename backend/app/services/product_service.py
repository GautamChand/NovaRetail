"""
NovaRetail — Product Service

Business logic for product and category management.
"""

from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models.product import Product, Category
from app.models.supplier import ProductSupplier
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductDetailResponse,
    CategoryCreate, CategoryUpdate, CategoryResponse,
)
from app.utils.exceptions import NotFoundException, AlreadyExistsException
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ProductService:
    """Business logic for product and category CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def list_categories(self) -> list[CategoryResponse]:
        """Get all categories ordered alphabetically."""
        categories = self.db.query(Category).order_by(Category.name).all()
        return [CategoryResponse.model_validate(c) for c in categories]

    def get_category(self, category_id: int) -> CategoryResponse:
        """Get a category by ID."""
        category = self.db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise NotFoundException("Category", category_id)
        return CategoryResponse.model_validate(category)

    def create_category(self, data: CategoryCreate) -> CategoryResponse:
        """Create a new category."""
        existing = self.db.query(Category).filter(Category.name == data.name).first()
        if existing:
            raise AlreadyExistsException("Category", "name", data.name)

        if data.parent_id:
            parent = self.db.query(Category).filter(Category.id == data.parent_id).first()
            if not parent:
                raise NotFoundException("Parent category", data.parent_id)

        category = Category(**data.model_dump())
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)

        logger.info("category_created", category_id=category.id, name=category.name)
        return CategoryResponse.model_validate(category)

    def update_category(self, category_id: int, data: CategoryUpdate) -> CategoryResponse:
        """Update an existing category."""
        category = self.db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise NotFoundException("Category", category_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(category, field, value)

        self.db.commit()
        self.db.refresh(category)
        return CategoryResponse.model_validate(category)

    @staticmethod
    def _to_product_response(product: Product) -> ProductResponse:
        """Map Product ORM model to ProductResponse."""
        return ProductResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            description=product.description,
            category_id=product.category_id,
            category_name=product.category.name if product.category else None,
            unit_price=float(product.unit_price),
            cost_price=float(product.cost_price),
            unit_of_measure=product.unit_of_measure,
            min_order_qty=product.min_order_qty,
            is_active=product.is_active,
            created_at=product.created_at,
            updated_at=product.updated_at,
        )

    def list_products(
        self,
        page: int = 1,
        page_size: int = 20,
        category_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> tuple[list[ProductResponse], int]:
        """List products with pagination and filtering."""
        query = self.db.query(Product).options(joinedload(Product.category))

        if category_id is not None:
            query = query.filter(Product.category_id == category_id)
        if is_active is not None:
            query = query.filter(Product.is_active == is_active)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                (Product.name.ilike(pattern)) | (Product.sku.ilike(pattern))
            )

        total = query.count()
        offset = (page - 1) * page_size
        products = query.order_by(Product.name).offset(offset).limit(page_size).all()

        return [self._to_product_response(p) for p in products], total

    def get_product(self, product_id: int) -> ProductResponse:
        """Get a product by ID."""
        product = (
            self.db.query(Product)
            .options(joinedload(Product.category))
            .filter(Product.id == product_id)
            .first()
        )
        if not product:
            raise NotFoundException("Product", product_id)
        return self._to_product_response(product)

    def get_product_detail(self, product_id: int) -> ProductDetailResponse:
        """Get extended product details including inventory and primary supplier."""
        product = (
            self.db.query(Product)
            .options(
                joinedload(Product.category),
                joinedload(Product.inventory),
                joinedload(Product.product_suppliers).joinedload(ProductSupplier.supplier),
            )
            .filter(Product.id == product_id)
            .first()
        )
        if not product:
            raise NotFoundException("Product", product_id)

        total_stock = sum(inv.quantity_on_hand for inv in product.inventory) if product.inventory else 0
        total_available = sum(inv.quantity_available for inv in product.inventory) if product.inventory else 0

        primary_ps = next((ps for ps in product.product_suppliers if ps.is_primary), None)
        primary_supplier_name = primary_ps.supplier.name if primary_ps and primary_ps.supplier else None
        lead_time = None
        if primary_ps:
            lead_time = primary_ps.lead_time_days or (
                primary_ps.supplier.lead_time_days if primary_ps.supplier else None
            )

        return ProductDetailResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            description=product.description,
            category_id=product.category_id,
            category_name=product.category.name if product.category else None,
            unit_price=float(product.unit_price),
            cost_price=float(product.cost_price),
            unit_of_measure=product.unit_of_measure,
            min_order_qty=product.min_order_qty,
            is_active=product.is_active,
            total_stock=total_stock,
            total_available=total_available,
            primary_supplier=primary_supplier_name,
            lead_time_days=lead_time,
            created_at=product.created_at,
            updated_at=product.updated_at,
        )

    def create_product(self, data: ProductCreate) -> ProductResponse:
        """Create a new product."""
        existing = self.db.query(Product).filter(Product.sku == data.sku).first()
        if existing:
            raise AlreadyExistsException("Product", "sku", data.sku)

        category = self.db.query(Category).filter(Category.id == data.category_id).first()
        if not category:
            raise NotFoundException("Category", data.category_id)

        product = Product(**data.model_dump())
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)

        logger.info("product_created", product_id=product.id, sku=product.sku)
        return self.get_product(product.id)

    def update_product(self, product_id: int, data: ProductUpdate) -> ProductResponse:
        """Update an existing product."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise NotFoundException("Product", product_id)

        update_data = data.model_dump(exclude_unset=True)
        if "category_id" in update_data:
            category = self.db.query(Category).filter(Category.id == update_data["category_id"]).first()
            if not category:
                raise NotFoundException("Category", update_data["category_id"])

        for field, value in update_data.items():
            setattr(product, field, value)

        self.db.commit()
        logger.info("product_updated", product_id=product.id)
        return self.get_product(product_id)

    def delete_product(self, product_id: int) -> None:
        """Soft-delete a product (set is_active=False)."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise NotFoundException("Product", product_id)

        product.is_active = False
        self.db.commit()
        logger.info("product_deactivated", product_id=product.id)
