"""
Pytest fixtures for Phase 2 backend tests.
Uses a dedicated isolated PostgreSQL database (`novaretail_test`) or transactional
session rollback? Even simpler and zero-side-effect: use SQLite in-memory with
StaticPool for fast, isolated unit/integration tests that never touch novaretail_db.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import get_db
from app.models import Base, Role, User, Warehouse, Customer
from app.services.auth_service import AuthService
from app.utils.constants import ROLE_ADMIN, ROLE_INVENTORY_MANAGER, ROLE_ANALYST


@pytest.fixture()
def db_session():
    """Create a fresh in-memory database per test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    # Seed roles + users + a warehouse & customer for CRUD tests
    admin_role = Role(name=ROLE_ADMIN, description="Admin")
    mgr_role = Role(name=ROLE_INVENTORY_MANAGER, description="Manager")
    analyst_role = Role(name=ROLE_ANALYST, description="Analyst")
    db.add_all([admin_role, mgr_role, analyst_role])
    db.flush()

    db.add_all([
        User(
            email="admin@novaretail.com",
            password_hash=AuthService.hash_password("AdminPassword123!"),
            full_name="Admin User",
            role_id=admin_role.id,
        ),
        User(
            email="manager@novaretail.com",
            password_hash=AuthService.hash_password("ManagerPassword123!"),
            full_name="Manager User",
            role_id=mgr_role.id,
        ),
        User(
            email="analyst@novaretail.com",
            password_hash=AuthService.hash_password("AnalystPassword123!"),
            full_name="Analyst User",
            role_id=analyst_role.id,
        ),
        Warehouse(name="Warehouse A", location="New York", capacity=10000),
        Customer(name="Acme Corp", email="orders@acme.com", segment="enterprise", region="East"),
    ])
    db.commit()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    """FastAPI TestClient wired to the isolated test DB session."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def get_auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    """Helper to authenticate and return Bearer Authorization headers."""
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert resp.status_code == 200
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
