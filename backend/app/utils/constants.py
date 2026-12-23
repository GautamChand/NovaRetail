"""
NovaRetail — Application Constants

Centralizes domain constants to avoid magic strings scattered across code.
"""

# User Roles (RBAC)
ROLE_ADMIN = "admin"
ROLE_INVENTORY_MANAGER = "inventory_manager"
ROLE_ANALYST = "analyst"
ALL_ROLES = [ROLE_ADMIN, ROLE_INVENTORY_MANAGER, ROLE_ANALYST]

# Stock Movement Types
MOVEMENT_INBOUND = "inbound"
MOVEMENT_OUTBOUND = "outbound"
MOVEMENT_ADJUSTMENT = "adjustment"
MOVEMENT_TRANSFER = "transfer"

# Order Statuses
SALES_ORDER_STATUSES = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
PURCHASE_ORDER_STATUSES = ["pending", "ordered", "shipped", "received", "cancelled"]

# Supplier Delivery Statuses
DELIVERY_ON_TIME = "on_time"
DELIVERY_LATE = "late"
DELIVERY_PARTIAL = "partial"
DELIVERY_FAILED = "failed"

# Risk & Priority Levels
RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"
RISK_CRITICAL = "CRITICAL"
