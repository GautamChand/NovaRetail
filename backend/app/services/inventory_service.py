"""
NovaRetail — Inventory Service

Business logic for inventory levels, manual adjustments, and stock movement audit trail.
"""

from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory, StockMovement
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.schemas.inventory import (
    InventoryResponse,
    InventoryAdjustment,
    StockMovementResponse,
)
from app.utils.exceptions import NotFoundException, ValidationException
from app.utils.logging import get_logger
from app.utils.constants import MOVEMENT_ADJUSTMENT

logger = get_logger(__name__)


class InventoryService:
    """Business logic for inventory queries and stock movements."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_inventory_response(inv: Inventory) -> InventoryResponse:
        """Map Inventory ORM model (with joined product & warehouse) to schema."""
        return InventoryResponse(
            id=inv.id,
            product_id=inv.product_id,
            product_name=inv.product.name if inv.product else None,
            product_sku=inv.product.sku if inv.product else None,
            warehouse_id=inv.warehouse_id,
            warehouse_name=inv.warehouse.name if inv.warehouse else None,
            quantity_on_hand=inv.quantity_on_hand,
            quantity_reserved=inv.quantity_reserved,
            quantity_available=inv.quantity_available,
            reorder_point=inv.reorder_point,
            safety_stock=inv.safety_stock,
            last_updated=inv.last_updated,
        )

    def list_inventory(
        self,
        page: int = 1,
        page_size: int = 20,
        warehouse_id: Optional[int] = None,
        low_stock_only: bool = False,
    ) -> tuple[list[InventoryResponse], int]:
        """List current inventory levels with optional warehouse/low-stock filtering."""
        query = (
            self.db.query(Inventory)
            .options(joinedload(Inventory.product), joinedload(Inventory.warehouse))
            .join(Product, Inventory.product_id == Product.id)
            .filter(Product.is_active == True)
        )

        if warehouse_id is not None:
            query = query.filter(Inventory.warehouse_id == warehouse_id)
        if low_stock_only:
            query = query.filter(Inventory.quantity_available <= Inventory.reorder_point)

        total = query.count()
        offset = (page - 1) * page_size
        items = query.order_by(Product.name).offset(offset).limit(page_size).all()

        return [self._to_inventory_response(inv) for inv in items], total

    def get_product_inventory(self, product_id: int) -> list[InventoryResponse]:
        """Get inventory levels for a specific product across all warehouses."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise NotFoundException("Product", product_id)

        items = (
            self.db.query(Inventory)
            .options(joinedload(Inventory.product), joinedload(Inventory.warehouse))
            .filter(Inventory.product_id == product_id)
            .all()
        )
        return [self._to_inventory_response(inv) for inv in items]

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryResponse:
        """Manually adjust inventory and append a StockMovement audit entry."""
        product = self.db.query(Product).filter(Product.id == adjustment.product_id).first()
        if not product:
            raise NotFoundException("Product", adjustment.product_id)

        warehouse = self.db.query(Warehouse).filter(Warehouse.id == adjustment.warehouse_id).first()
        if not warehouse:
            raise NotFoundException("Warehouse", adjustment.warehouse_id)

        inv = (
            self.db.query(Inventory)
            .filter(
                Inventory.product_id == adjustment.product_id,
                Inventory.warehouse_id == adjustment.warehouse_id,
            )
            .first()
        )

        if not inv:
            inv = Inventory(
                product_id=adjustment.product_id,
                warehouse_id=adjustment.warehouse_id,
                quantity_on_hand=0,
                quantity_reserved=0,
                quantity_available=0,
            )
            self.db.add(inv)

        new_qty = inv.quantity_on_hand + adjustment.quantity_change
        if new_qty < 0:
            raise ValidationException(
                f"Adjustment would result in negative inventory: "
                f"current={inv.quantity_on_hand}, change={adjustment.quantity_change}"
            )

        inv.quantity_on_hand = new_qty
        inv.quantity_available = new_qty - inv.quantity_reserved

        movement = StockMovement(
            product_id=adjustment.product_id,
            warehouse_id=adjustment.warehouse_id,
            movement_type=MOVEMENT_ADJUSTMENT,
            quantity=adjustment.quantity_change,
            reference_type="manual",
            notes=adjustment.reason,
        )
        self.db.add(movement)
        self.db.commit()
        self.db.refresh(inv)

        logger.info(
            "inventory_adjusted",
            product_id=adjustment.product_id,
            warehouse_id=adjustment.warehouse_id,
            change=adjustment.quantity_change,
            new_qty=inv.quantity_on_hand,
        )

        return InventoryResponse(
            id=inv.id,
            product_id=inv.product_id,
            product_name=product.name,
            product_sku=product.sku,
            warehouse_id=inv.warehouse_id,
            warehouse_name=warehouse.name,
            quantity_on_hand=inv.quantity_on_hand,
            quantity_reserved=inv.quantity_reserved,
            quantity_available=inv.quantity_available,
            reorder_point=inv.reorder_point,
            safety_stock=inv.safety_stock,
            last_updated=inv.last_updated,
        )

    def list_stock_movements(
        self,
        product_id: Optional[int] = None,
        warehouse_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[StockMovementResponse], int]:
        """List stock movements (audit trail) with optional filtering."""
        query = self.db.query(StockMovement).options(
            joinedload(StockMovement.product),
            joinedload(StockMovement.warehouse),
        )

        if product_id is not None:
            query = query.filter(StockMovement.product_id == product_id)
        if warehouse_id is not None:
            query = query.filter(StockMovement.warehouse_id == warehouse_id)

        total = query.count()
        offset = (page - 1) * page_size
        movements = (
            query
            .order_by(StockMovement.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        result = [
            StockMovementResponse(
                id=m.id,
                product_id=m.product_id,
                product_name=m.product.name if m.product else None,
                warehouse_id=m.warehouse_id,
                warehouse_name=m.warehouse.name if m.warehouse else None,
                movement_type=m.movement_type,
                quantity=m.quantity,
                reference_type=m.reference_type,
                reference_id=m.reference_id,
                notes=m.notes,
                created_at=m.created_at,
            )
            for m in movements
        ]
        return result, total
