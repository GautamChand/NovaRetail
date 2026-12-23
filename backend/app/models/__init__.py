"""
NovaRetail — Central Model Registry

Every ORM model MUST be imported here so Base.metadata knows about all 20 tables
for Alembic migration auto-detection.
"""

from app.database.base import Base

from app.models.user import Role, User
from app.models.product import Category, Product
from app.models.supplier import Supplier, ProductSupplier
from app.models.warehouse import Warehouse
from app.models.inventory import Inventory, StockMovement
from app.models.customer import Customer
from app.models.order import (
    SalesOrder, SalesOrderItem,
    PurchaseOrder, PurchaseOrderItem,
    SupplierDelivery,
)
from app.models.forecast import DemandForecast, ForecastModel
from app.models.analytics import (
    InventoryRecommendation,
    AnalyticsSnapshot,
    AIAnalysisHistory,
)

__all__ = [
    "Base",
    "Role", "User",
    "Category", "Product",
    "Supplier", "ProductSupplier",
    "Warehouse",
    "Inventory", "StockMovement",
    "Customer",
    "SalesOrder", "SalesOrderItem",
    "PurchaseOrder", "PurchaseOrderItem",
    "SupplierDelivery",
    "DemandForecast", "ForecastModel",
    "InventoryRecommendation",
    "AnalyticsSnapshot",
    "AIAnalysisHistory",
]
