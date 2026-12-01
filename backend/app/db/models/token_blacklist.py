"""TokenBlacklist ORM model for JWT logout/revocation."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin, utc_now


class TokenBlacklist(UUIDPrimaryKeyMixin, Base):
    """Stores revoked JWT IDs (jti) until their natural expiration."""

    __tablename__ = "token_blacklist"
    __table_args__ = (
        Index("ix_token_blacklist_jti", "jti", unique=True),
        Index("ix_token_blacklist_expires_at", "expires_at"),
    )

    jti: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
