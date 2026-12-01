"""User repository for database operations."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models.user import User


class UserRepository:
    """Data access methods for User entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return self.db.scalar(stmt)

    def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        return self.db.scalar(stmt)

    def search_active(self, query: str | None = None, limit: int = 20) -> list[User]:
        stmt = select(User).where(User.is_active.is_(True))
        if query:
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    User.username.ilike(pattern),
                    User.email.ilike(pattern),
                    User.full_name.ilike(pattern),
                )
            )
        stmt = stmt.order_by(User.full_name.asc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create(self, email: str, username: str, full_name: str, hashed_password: str) -> User:
        user = User(
            email=email.lower(),
            username=username,
            full_name=full_name,
            hashed_password=hashed_password,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
