"""
NovaRetail — Dashboard API Route
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.supplier import Supplier
from app.models.order import SalesOrder, PurchaseOrder
from app.models.customer import Customer
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=ApiResponse, summary="Get dashboard KPIs")
async def get_dashboard_summary(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Get high-level KPIs for the dashboard."""
    total_products = db.query(func.count(Product.id)).filter(Product.is_active == True).scalar() or 0
    total_inventory_value = (
        db.query(func.sum(Inventory.quantity_on_hand * Product.cost_price))
        .join(Product, Inventory.product_id == Product.id)
        .scalar()
    ) or 0
    total_stock_units = db.query(func.sum(Inventory.quantity_on_hand)).scalar() or 0
    low_stock_count = (
        db.query(func.count(Inventory.id))
        .filter(Inventory.quantity_available <= Inventory.reorder_point)
        .filter(Inventory.reorder_point > 0)
        .scalar()
    ) or 0
    total_suppliers = db.query(func.count(Supplier.id)).filter(Supplier.is_active == True).scalar() or 0
    total_sales_orders = db.query(func.count(SalesOrder.id)).scalar() or 0
    pending_purchase_orders = (
        db.query(func.count(PurchaseOrder.id))
        .filter(PurchaseOrder.status == "pending")
        .scalar()
    ) or 0
    total_customers = db.query(func.count(Customer.id)).scalar() or 0

    return ApiResponse(
        status="success",
        data={
            "total_products": total_products,
            "total_stock_units": total_stock_units,
            "total_inventory_value": round(float(total_inventory_value), 2),
            "low_stock_items": low_stock_count,
            "total_suppliers": total_suppliers,
            "total_sales_orders": total_sales_orders,
            "pending_purchase_orders": pending_purchase_orders,
            "total_customers": total_customers,
            "total_revenue": None,
            "inventory_turnover": None,
            "dead_stock_value": None,
            "overstock_value": None,
            "forecasted_revenue": None,
        },
    )


@router.get("/sales", response_model=ApiResponse)
def sales_by_day(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Daily fulfilled sales by SKU for the authenticated workspace."""
    from app.models.order import SalesOrderItem

    rows = (
        db.query(SalesOrder.order_date, Product.sku, Product.name,
                 func.sum(SalesOrderItem.quantity), func.sum(SalesOrderItem.line_total))
        .select_from(SalesOrderItem)
        .join(SalesOrder, SalesOrder.id == SalesOrderItem.sales_order_id)
        .join(Product, Product.id == SalesOrderItem.product_id)
        .filter(SalesOrder.status.in_(("delivered", "completed")))
        .group_by(SalesOrder.order_date, Product.sku, Product.name)
        .order_by(SalesOrder.order_date, Product.sku)
    )
    return ApiResponse(status="success", data=[
        dict(date=day.isoformat(), sku=sku, name=name, units=units, revenue=float(total))
        for day, sku, name, units, total in rows
    ])
