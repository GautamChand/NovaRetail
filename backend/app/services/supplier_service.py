"""
NovaRetail — Supplier Service

Business logic for supplier CRUD and product-supplier relationships.
"""

from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models.supplier import Supplier, ProductSupplier
from app.models.product import Product
from app.schemas.supplier import (
    SupplierCreate, SupplierUpdate, SupplierResponse,
    ProductSupplierCreate, ProductSupplierResponse,
)
from app.utils.exceptions import NotFoundException, AlreadyExistsException
from app.utils.logging import get_logger

logger = get_logger(__name__)


class SupplierService:
    """Business logic for supplier management."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_supplier_response(s: Supplier) -> SupplierResponse:
        return SupplierResponse(
            id=s.id,
            name=s.name,
            contact_email=s.contact_email,
            contact_phone=s.contact_phone,
            address=s.address,
            lead_time_days=s.lead_time_days,
            rating=float(s.rating),
            is_active=s.is_active,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )

    def list_suppliers(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
    ) -> tuple[list[SupplierResponse], int]:
        """List suppliers with pagination."""
        query = self.db.query(Supplier)
        if is_active is not None:
            query = query.filter(Supplier.is_active == is_active)

        total = query.count()
        offset = (page - 1) * page_size
        suppliers = query.order_by(Supplier.name).offset(offset).limit(page_size).all()

        return [self._to_supplier_response(s) for s in suppliers], total

    def get_supplier(self, supplier_id: int) -> SupplierResponse:
        """Get a supplier by ID."""
        supplier = self.db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise NotFoundException("Supplier", supplier_id)
        return self._to_supplier_response(supplier)

    def create_supplier(self, data: SupplierCreate) -> SupplierResponse:
        """Create a new supplier."""
        supplier = Supplier(**data.model_dump())
        self.db.add(supplier)
        self.db.commit()
        self.db.refresh(supplier)

        logger.info("supplier_created", supplier_id=supplier.id, name=supplier.name)
        return self._to_supplier_response(supplier)

    def update_supplier(self, supplier_id: int, data: SupplierUpdate) -> SupplierResponse:
        """Update an existing supplier."""
        supplier = self.db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise NotFoundException("Supplier", supplier_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(supplier, field, value)

        self.db.commit()
        self.db.refresh(supplier)

        logger.info("supplier_updated", supplier_id=supplier.id)
        return self._to_supplier_response(supplier)

    def link_product_supplier(self, data: ProductSupplierCreate) -> ProductSupplierResponse:
        """Link a supplier to a product."""
        product = self.db.query(Product).filter(Product.id == data.product_id).first()
        if not product:
            raise NotFoundException("Product", data.product_id)

        supplier = self.db.query(Supplier).filter(Supplier.id == data.supplier_id).first()
        if not supplier:
            raise NotFoundException("Supplier", data.supplier_id)

        existing = (
            self.db.query(ProductSupplier)
            .filter(
                ProductSupplier.product_id == data.product_id,
                ProductSupplier.supplier_id == data.supplier_id,
            )
            .first()
        )
        if existing:
            raise AlreadyExistsException(
                "ProductSupplier", "product_id+supplier_id",
                f"{data.product_id}+{data.supplier_id}",
            )

        if data.is_primary:
            self.db.query(ProductSupplier).filter(
                ProductSupplier.product_id == data.product_id,
                ProductSupplier.is_primary == True,
            ).update({"is_primary": False})

        ps = ProductSupplier(**data.model_dump())
        self.db.add(ps)
        self.db.commit()
        self.db.refresh(ps)

        logger.info(
            "product_supplier_linked",
            product_id=data.product_id,
            supplier_id=data.supplier_id,
            is_primary=data.is_primary,
        )

        return ProductSupplierResponse(
            id=ps.id,
            product_id=ps.product_id,
            supplier_id=ps.supplier_id,
            supplier_name=supplier.name,
            supply_price=float(ps.supply_price),
            is_primary=ps.is_primary,
            lead_time_days=ps.lead_time_days,
        )

    def get_supplier_products(self, supplier_id: int) -> list[ProductSupplierResponse]:
        """Get all products supplied by a specific supplier."""
        supplier = self.db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise NotFoundException("Supplier", supplier_id)

        links = (
            self.db.query(ProductSupplier)
            .options(joinedload(ProductSupplier.supplier))
            .filter(ProductSupplier.supplier_id == supplier_id)
            .all()
        )

        return [
            ProductSupplierResponse(
                id=ps.id,
                product_id=ps.product_id,
                supplier_id=ps.supplier_id,
                supplier_name=supplier.name,
                supply_price=float(ps.supply_price),
                is_primary=ps.is_primary,
                lead_time_days=ps.lead_time_days,
            )
            for ps in links
        ]
