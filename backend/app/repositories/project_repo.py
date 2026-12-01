"""Project and ProjectMember repository."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.project import Project
from app.db.models.project_member import ProjectMember


class ProjectRepository:
    """Data access methods for Project and ProjectMember entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, project_id: str) -> Project | None:
        stmt = (
            select(Project)
            .options(selectinload(Project.members).selectinload(ProjectMember.user))
            .where(Project.id == project_id)
        )
        return self.db.scalar(stmt)

    def list_for_user(self, user_id: str, page: int = 1, page_size: int = 20) -> tuple[list[Project], int]:
        """Return paginated projects where user is owner or member."""
        member_project_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)
        base_filter = or_(Project.owner_id == user_id, Project.id.in_(member_project_ids))

        total_stmt = select(func.count()).select_from(Project).where(base_filter)
        total = self.db.scalar(total_stmt) or 0

        stmt = (
            select(Project)
            .options(selectinload(Project.members).selectinload(ProjectMember.user))
            .where(base_filter)
            .order_by(Project.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        projects = list(self.db.scalars(stmt).all())
        return projects, total

    def create(self, name: str, description: str | None, owner_id: str) -> Project:
        project = Project(name=name, description=description, owner_id=owner_id)
        self.db.add(project)
        self.db.flush()

        # Automatically add owner to project_members so membership queries stay uniform
        owner_member = ProjectMember(project_id=project.id, user_id=owner_id)
        self.db.add(owner_member)
        self.db.commit()
        return self.get_by_id(project.id)  # type: ignore[return-value]

    def update(self, project: Project, updates: dict) -> Project:
        for key, value in updates.items():
            setattr(project, key, value)
        self.db.commit()
        return self.get_by_id(project.id)  # type: ignore[return-value]

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()

    def is_member(self, project_id: str, user_id: str) -> bool:
        stmt = select(ProjectMember.id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        return self.db.scalar(stmt) is not None

    def add_member(self, project_id: str, user_id: str) -> ProjectMember:
        member = ProjectMember(project_id=project_id, user_id=user_id)
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def remove_member(self, project_id: str, user_id: str) -> bool:
        stmt = select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        member = self.db.scalar(stmt)
        if member is None:
            return False
        self.db.delete(member)
        self.db.commit()
        return True
