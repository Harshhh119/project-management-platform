"""Health check endpoint."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import APIResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=APIResponse[dict[str, str]], status_code=status.HTTP_200_OK)
def health_check(db: Session = Depends(get_db)) -> APIResponse[dict[str, str]]:
    """Verify API and database connectivity."""
    db.execute(text("SELECT 1"))
    return APIResponse(message="Service healthy", data={"status": "ok", "database": "connected"})
