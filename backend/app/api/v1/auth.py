"""Authentication API endpoints."""

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import bearer_scheme, get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.common import APIResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> APIResponse[UserResponse]:
    """Register a new user account."""
    user = AuthService(db).register(payload)
    return APIResponse(
        message="User registered successfully",
        data=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_200_OK,
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> APIResponse[TokenResponse]:
    """Authenticate a user and issue a JWT access token."""
    token_data = AuthService(db).login(payload)
    return APIResponse(message="Login successful", data=token_data)


@router.post(
    "/logout",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Revoke the current JWT access token."""
    AuthService(db).logout(token=credentials.credentials, user=current_user)
    return APIResponse(message="Logged out successfully", data=None)


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
)
def get_me(current_user: User = Depends(get_current_user)) -> APIResponse[UserResponse]:
    """Return the currently authenticated user's profile."""
    return APIResponse(
        message="User profile retrieved",
        data=UserResponse.model_validate(current_user),
    )
