"""
NovaRetail — Authentication API Routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.deps import get_current_user, get_current_user_role
from app.models.user import User
from app.schemas.auth import (
    UserCreate, LoginRequest, TokenRefreshRequest, UserResponse,
)
from app.schemas.common import ApiResponse
from app.services.auth_service import AuthService
from app.utils.exceptions import (
    AuthenticationException,
    AlreadyExistsException,
    NotFoundException,
    ValidationException,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user account."""
    try:
        user = AuthService(db).register(user_data)
        return ApiResponse(status="success", data=user.model_dump())
    except AlreadyExistsException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
    except (NotFoundException, ValidationException) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.post("/login", response_model=ApiResponse, summary="Login and get JWT tokens")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    OAuth2 password login (username = email). Compatible with Swagger Authorize button.
    """
    try:
        tokens = AuthService(db).login(email=form_data.username, password=form_data.password)
        return ApiResponse(status="success", data=tokens.model_dump())
    except AuthenticationException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/login/json", response_model=ApiResponse, summary="JSON Login")
async def login_json(credentials: LoginRequest, db: Session = Depends(get_db)):
    """JSON body login endpoint for frontend and API clients."""
    try:
        tokens = AuthService(db).login(email=credentials.email, password=credentials.password)
        return ApiResponse(status="success", data=tokens.model_dump())
    except AuthenticationException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/refresh", response_model=ApiResponse, summary="Refresh access token")
async def refresh_token(request: TokenRefreshRequest, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new token pair."""
    try:
        tokens = AuthService(db).refresh_token(request.refresh_token)
        return ApiResponse(status="success", data=tokens.model_dump())
    except AuthenticationException as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=e.message)


@router.get("/me", response_model=ApiResponse, summary="Get current user profile")
async def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the profile of the currently authenticated user."""
    role_name = get_current_user_role(current_user, db)
    user_data = UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=role_name,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
    )
    return ApiResponse(status="success", data=user_data.model_dump())
