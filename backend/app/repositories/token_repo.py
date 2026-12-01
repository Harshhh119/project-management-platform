"""Token blacklist repository for JWT revocation."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.token_blacklist import TokenBlacklist


class TokenRepository:
    """Data access methods for revoked JWT tokens."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def is_blacklisted(self, jti: str) -> bool:
        stmt = select(TokenBlacklist.id).where(TokenBlacklist.jti == jti)
        return self.db.scalar(stmt) is not None

    def blacklist(self, jti: str, user_id: str, expires_at: datetime) -> TokenBlacklist:
        entry = TokenBlacklist(jti=jti, user_id=user_id, expires_at=expires_at)
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry
