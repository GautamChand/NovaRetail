"""
NovaRetail — Database Seed Script (Phase 2)

Seeds:
  1. The 3 RBAC roles: admin, inventory_manager, analyst
  2. Default demo user accounts for each role (idempotent)

Run inside Docker:
  docker compose exec backend python -m scripts.seed_database
"""

import sys
from pathlib import Path

# Ensure /app (backend root) is on sys.path when invoked directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database.session import SessionLocal
from app.models.user import Role, User
from app.services.auth_service import AuthService
from app.utils.constants import ROLE_ADMIN, ROLE_INVENTORY_MANAGER, ROLE_ANALYST
from app.utils.logging import setup_logging, get_logger

logger = get_logger(__name__)

ROLES_TO_SEED = [
    {
        "name": ROLE_ADMIN,
        "description": "Full system access: users, products, suppliers, warehouses, config, analytics",
    },
    {
        "name": ROLE_INVENTORY_MANAGER,
        "description": "Manage inventory, purchase orders, forecasts, reorder and risk workflows",
    },
    {
        "name": ROLE_ANALYST,
        "description": "Read dashboards, run analytics, export reports, use AI assistant",
    },
]

DEMO_USERS = [
    {
        "email": "admin@novaretail.com",
        "password": "AdminPassword123!",
        "full_name": "NovaRetail Admin",
        "role": ROLE_ADMIN,
    },
    {
        "email": "manager@novaretail.com",
        "password": "ManagerPassword123!",
        "full_name": "Inventory Manager",
        "role": ROLE_INVENTORY_MANAGER,
    },
    {
        "email": "analyst@novaretail.com",
        "password": "AnalystPassword123!",
        "full_name": "Supply Chain Analyst",
        "role": ROLE_ANALYST,
    },
]


def seed() -> None:
    """Seed RBAC roles and demo users idempotently."""
    setup_logging()
    db = SessionLocal()
    try:
        role_map: dict[str, Role] = {}
        for role_data in ROLES_TO_SEED:
            role = db.query(Role).filter(Role.name == role_data["name"]).first()
            if not role:
                role = Role(**role_data)
                db.add(role)
                db.flush()
                logger.info("seeded_role", role=role.name)
            role_map[role.name] = role

        for user_data in DEMO_USERS:
            existing = db.query(User).filter(User.email == user_data["email"]).first()
            if not existing:
                user = User(
                    email=user_data["email"],
                    password_hash=AuthService.hash_password(user_data["password"]),
                    full_name=user_data["full_name"],
                    role_id=role_map[user_data["role"]].id,
                    is_active=True,
                )
                db.add(user)
                logger.info("seeded_user", email=user_data["email"], role=user_data["role"])

        db.commit()
        print("Seed completed successfully: roles + demo users ready.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
