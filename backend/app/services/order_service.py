"""
NovaRetail — Order Service

Business logic for sales orders and purchase orders.
"""

from datetime import timedelta
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models.order import (
    SalesOrder, SalesOrderItem,
    PurchaseOrder, PurchaseOrderItem,
)
from app.models.product import Product
from app.models.supplier import Supplier
from app.models.warehouse import Warehouse
from app.models.customer import Customer
from app.schemas.order import (
    SalesOrderCreate, SalesOrderResponse, SalesOrderItemResponse,
    PurchaseOrderCreate, PurchaseOrderResponse, PurchaseOrderItemResponse,
)
from app.utils.exceptions import NotFoundException
from app.utils.logging import get_logger

logger = get_logger(__name__)


class OrderService:
    """Business logic for sales and purchase order management."""

    def __init__(self, db: Session):
        self.db = db

    def list_sales_orders(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
    ) -> tuple[list[SalesOrderResponse], int]:
        """List sales orders with pagination."""
        query = self.db.query(SalesOrder)
        if status:
            query = query.filter(SalesOrder.status == status)

        total = query.count()
        offset = (page - 1) * page_size
        orders = (
            query
            .options(
                joinedload(SalesOrder.customer),
                joinedload(SalesOrder.warehouse),
                joinedload(SalesOrder.items).joinedload(SalesOrderItem.product),
            )
            .order_by(SalesOrder.order_date.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return [self._map_sales_order(o) for o in orders], total

    def create_sales_order(self, data: SalesOrderCreate) -> SalesOrderResponse:
        """Create a sales order with validated customer, warehouse, and line items."""
        customer = self.db.query(Customer).filter(Customer.id == data.customer_id).first()
        if not customer:
            raise NotFoundException("Customer", data.customer_id)

        warehouse = self.db.query(Warehouse).filter(Warehouse.id == data.warehouse_id).first()
        if not warehouse:
            raise NotFoundException("Warehouse", data.warehouse_id)

        order = SalesOrder(
            customer_id=data.customer_id,
            warehouse_id=data.warehouse_id,
            order_date=data.order_date,
            status="confirmed",
            total_amount=0,
        )
        self.db.add(order)
        self.db.flush()

        total_amount = 0.0
        for item_data in data.items:
            product = self.db.query(Product).filter(Product.id == item_data.product_id).first()
            if not product:
                raise NotFoundException("Product", item_data.product_id)

            line_total = round(
                item_data.quantity * item_data.unit_price * (1 - item_data.discount / 100),
                2,
            )
            total_amount += line_total
            self.db.add(SalesOrderItem(
                sales_order_id=order.id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                discount=item_data.discount,
                line_total=line_total,
            ))

        order.total_amount = round(total_amount, 2)
        self.db.commit()

        loaded = (
            self.db.query(SalesOrder)
            .options(
                joinedload(SalesOrder.customer),
                joinedload(SalesOrder.warehouse),
                joinedload(SalesOrder.items).joinedload(SalesOrderItem.product),
            )
            .filter(SalesOrder.id == order.id)
            .first()
        )
        logger.info("sales_order_created", order_id=order.id, total=float(order.total_amount))
        return self._map_sales_order(loaded)

    @staticmethod
    def _map_sales_order(order: SalesOrder) -> SalesOrderResponse:
        return SalesOrderResponse(
            id=order.id,
            customer_id=order.customer_id,
            customer_name=order.customer.name if order.customer else None,
            warehouse_id=order.warehouse_id,
            warehouse_name=order.warehouse.name if order.warehouse else None,
            order_date=order.order_date,
            status=order.status,
            total_amount=float(order.total_amount),
            items=[
                SalesOrderItemResponse(
                    id=item.id,
                    product_id=item.product_id,
                    product_name=item.product.name if item.product else None,
                    quantity=item.quantity,
                    unit_price=float(item.unit_price),
                    discount=float(item.discount),
                    line_total=float(item.line_total),
                )
                for item in order.items
            ],
            created_at=order.created_at,
        )

    def list_purchase_orders(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        supplier_id: Optional[int] = None,
    ) -> tuple[list[PurchaseOrderResponse], int]:
        """List purchase orders with pagination and filtering."""
        query = self.db.query(PurchaseOrder)
        if status:
            query = query.filter(PurchaseOrder.status == status)
        if supplier_id is not None:
            query = query.filter(PurchaseOrder.supplier_id == supplier_id)

        total = query.count()
        offset = (page - 1) * page_size
        orders = (
            query
            .options(
                joinedload(PurchaseOrder.supplier),
                joinedload(PurchaseOrder.warehouse),
                joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
            )
            .order_by(PurchaseOrder.order_date.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return [self._map_purchase_order(o) for o in orders], total

    def create_purchase_order(self, data: PurchaseOrderCreate) -> PurchaseOrderResponse:
        """Create a purchase order with line items."""
        supplier = self.db.query(Supplier).filter(Supplier.id == data.supplier_id).first()
        if not supplier:
            raise NotFoundException("Supplier", data.supplier_id)

        warehouse = self.db.query(Warehouse).filter(Warehouse.id == data.warehouse_id).first()
        if not warehouse:
            raise NotFoundException("Warehouse", data.warehouse_id)

        expected_delivery = data.expected_delivery or (
            data.order_date + timedelta(days=supplier.lead_time_days)
        )

        order = PurchaseOrder(
            supplier_id=data.supplier_id,
            warehouse_id=data.warehouse_id,
            order_date=data.order_date,
            expected_delivery=expected_delivery,
            status="pending",
            total_amount=0,
        )
        self.db.add(order)
        self.db.flush()

        total_amount = 0.0
        for item_data in data.items:
            product = self.db.query(Product).filter(Product.id == item_data.product_id).first()
            if not product:
                raise NotFoundException("Product", item_data.product_id)

            line_total = round(item_data.quantity * item_data.unit_price, 2)
            total_amount += line_total
            self.db.add(PurchaseOrderItem(
                purchase_order_id=order.id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                line_total=line_total,
            ))

        order.total_amount = round(total_amount, 2)
        self.db.commit()

        loaded = (
            self.db.query(PurchaseOrder)
            .options(
                joinedload(PurchaseOrder.supplier),
                joinedload(PurchaseOrder.warehouse),
                joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
            )
            .filter(PurchaseOrder.id == order.id)
            .first()
        )
        logger.info("purchase_order_created", order_id=order.id, supplier_id=data.supplier_id)
        return self._map_purchase_order(loaded)

    @staticmethod
    def _map_purchase_order(order: PurchaseOrder) -> PurchaseOrderResponse:
        return PurchaseOrderResponse(
            id=order.id,
            supplier_id=order.supplier_id,
            supplier_name=order.supplier.name if order.supplier else None,
            warehouse_id=order.warehouse_id,
            warehouse_name=order.warehouse.name if order.warehouse else None,
            order_date=order.order_date,
            expected_delivery=order.expected_delivery,
            status=order.status,
            total_amount=float(order.total_amount),
            items=[
                PurchaseOrderItemResponse(
                    id=item.id,
                    product_id=item.product_id,
                    product_name=item.product.name if item.product else None,
                    quantity=item.quantity,
                    unit_price=float(item.unit_price),
                    line_total=float(item.line_total),
                )
                for item in order.items
            ],
            created_at=order.created_at,
        )
