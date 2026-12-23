"""
NovaRetail — Shared API Dependencies (DB Session, JWT Auth, RBAC)
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User, Role
from app.services.auth_service import AuthService
from app.utils.exceptions import AuthenticationException
from app.utils.constants import ROLE_ADMIN, ROLE_INVENTORY_MANAGER, ROLE_ANALYST

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the active User."""
    try:
        return AuthService(db).get_current_user(token)
    except AuthenticationException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user_role(user: User, db: Session) -> str:
    """Return the user's role name."""
    if user.role is not None:
        return user.role.name
    role = db.query(Role).filter(Role.id == user.role_id).first()
    return role.name if role else ROLE_ANALYST


def require_role(*allowed_roles: str):
    """Dependency factory enforcing Role-Based Access Control (RBAC)."""
    async def role_checker(
        user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
    ) -> User:
        role_name = get_current_user_role(user, db)
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' does not have permission. Required: {list(allowed_roles)}",
            )
        return user

    return role_checker


require_admin = require_role(ROLE_ADMIN)
require_admin_or_manager = require_role(ROLE_ADMIN, ROLE_INVENTORY_MANAGER)
require_any_role = require_role(ROLE_ADMIN, ROLE_INVENTORY_MANAGER, ROLE_ANALYST)
