"""
NovaRetail — Authentication Service

Handles user registration, login, bcrypt password hashing, and JWT issuance/verification.
"""

from datetime import datetime, timedelta

from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models.user import User, Role
from app.schemas.auth import UserCreate, TokenResponse, UserResponse
from app.utils.exceptions import (
    AuthenticationException,
    AlreadyExistsException,
    NotFoundException,
    ValidationException,
)
from app.utils.logging import get_logger
from app.utils.constants import ALL_ROLES

logger = get_logger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Business logic for authentication and JWT management."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a plain-text password using salted bcrypt."""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a plain-text password against a bcrypt hash."""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(user_id: int, email: str, role: str) -> str:
        """Create a short-lived JWT access token."""
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "exp": expire,
            "type": "access",
        }
        return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)

    @staticmethod
    def create_refresh_token(user_id: int) -> str:
        """Create a long-lived JWT refresh token."""
        expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
        payload = {
            "sub": str(user_id),
            "exp": expire,
            "type": "refresh",
        }
        return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)

    @staticmethod
    def decode_token(token: str) -> dict:
        """Decode and verify a JWT signature and expiration."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            if payload.get("sub") is None:
                raise AuthenticationException("Invalid token: missing subject")
            return payload
        except JWTError as e:
            raise AuthenticationException(f"Invalid token: {str(e)}")

    def register(self, user_data: UserCreate) -> UserResponse:
        """Register a new user with a hashed password and validated role."""
        existing_user = self.db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise AlreadyExistsException("User", "email", user_data.email)

        if user_data.role not in ALL_ROLES:
            raise ValidationException(
                f"Invalid role '{user_data.role}'. Must be one of: {ALL_ROLES}"
            )

        role = self.db.query(Role).filter(Role.name == user_data.role).first()
        if not role:
            raise NotFoundException("Role", user_data.role)

        user = User(
            email=user_data.email,
            password_hash=self.hash_password(user_data.password),
            full_name=user_data.full_name,
            role_id=role.id,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        logger.info("user_registered", user_id=user.id, email=user.email, role=role.name)

        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=role.name,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    def login(self, email: str, password: str) -> TokenResponse:
        """Authenticate credentials and issue access + refresh JWTs."""
        user = (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.email == email)
            .first()
        )
        if not user or not self.verify_password(password, user.password_hash):
            raise AuthenticationException("Invalid email or password")

        if not user.is_active:
            raise AuthenticationException("Account is deactivated")

        role_name = user.role.name if user.role else "analyst"
        access_token = self.create_access_token(user.id, user.email, role_name)
        refresh_token = self.create_refresh_token(user.id)

        logger.info("user_login", user_id=user.id, email=user.email)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
        )

    def refresh_token(self, refresh_token_str: str) -> TokenResponse:
        """Exchange a valid refresh token for a fresh token pair."""
        payload = self.decode_token(refresh_token_str)
        if payload.get("type") != "refresh":
            raise AuthenticationException("Invalid token type: expected refresh token")

        user_id = int(payload["sub"])
        user = (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.id == user_id)
            .first()
        )
        if not user or not user.is_active:
            raise AuthenticationException("User not found or deactivated")

        role_name = user.role.name if user.role else "analyst"
        return TokenResponse(
            access_token=self.create_access_token(user.id, user.email, role_name),
            refresh_token=self.create_refresh_token(user.id),
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
        )

    def get_current_user(self, token: str) -> User:
        """Validate an access token and return the active User with role loaded."""
        payload = self.decode_token(token)
        if payload.get("type") != "access":
            raise AuthenticationException("Invalid token type: expected access token")

        user_id = int(payload["sub"])
        user = (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.id == user_id)
            .first()
        )
        if not user:
            raise AuthenticationException("User not found")
        if not user.is_active:
            raise AuthenticationException("Account is deactivated")

        return user
