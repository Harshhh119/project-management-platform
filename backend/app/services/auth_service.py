"""Authentication service handling registration, login, and JWT logout."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.models.user import User
from app.repositories.token_repo import TokenRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse


class AuthService:
    """Business logic for user registration, login, and token revocation."""

    def __init__(self, db: Session) -> None:
        self.user_repo = UserRepository(db)
        self.token_repo = TokenRepository(db)

    def register(self, payload: UserRegisterRequest) -> User:
        if self.user_repo.get_by_email(payload.email):
            raise ConflictError("A user with this email already exists")
        if self.user_repo.get_by_username(payload.username):
            raise ConflictError("A user with this username already exists")

        hashed_pw = hash_password(payload.password)
        return self.user_repo.create(
            email=payload.email,
            username=payload.username,
            full_name=payload.full_name,
            hashed_password=hashed_pw,
        )

    def login(self, payload: UserLoginRequest) -> TokenResponse:
        user = self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("User account is inactive")

        token, _jti, _expires_at = create_access_token(subject=user.id)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def logout(self, token: str, user: User) -> None:
        payload = decode_access_token(token)
        jti = payload["jti"]
        exp_ts = payload.get("exp")
        expires_at = (
            datetime.fromtimestamp(exp_ts, tz=timezone.utc)
            if exp_ts
            else datetime.now(timezone.utc)
        )
        if not self.token_repo.is_blacklisted(jti):
            self.token_repo.blacklist(jti=jti, user_id=user.id, expires_at=expires_at)
