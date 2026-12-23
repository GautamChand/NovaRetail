"""
NovaRetail — Authentication Schemas
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    role: str = Field(default="analyst", description="admin, inventory_manager, or analyst")


class LoginRequest(BaseModel):
    """Schema for JSON login requests."""
    email: EmailStr
    password: str


class TokenRefreshRequest(BaseModel):
    """Schema for token refresh endpoint."""
    refresh_token: str


class TokenResponse(BaseModel):
    """JWT token pair returned after login or refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    """User data returned in API responses (never includes password_hash)."""
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
