"""User lookup API endpoint for member selection."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.repositories.user_repo import UserRepository
from app.schemas.auth import UserResponse
from app.schemas.common import APIResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=APIResponse[list[UserResponse]],
    status_code=status.HTTP_200_OK,
)
def search_users(
    q: str | None = Query(default=None, max_length=100),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[list[UserResponse]]:
    """Search active users by name, username, or email."""
    users = UserRepository(db).search_active(query=q)
    return APIResponse(
        message="Users retrieved",
        data=[UserResponse.model_validate(u) for u in users],
    )
