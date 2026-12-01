"""Project service with centralized PBAC authorization."""

from sqlalchemy.orm import Session

from app.authorization.pbac import authorize
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.db.models.project import Project
from app.db.models.project_member import ProjectMember
from app.db.models.user import User
from app.repositories.project_repo import ProjectRepository
from app.repositories.user_repo import UserRepository
from app.schemas.project import ProjectCreateRequest, ProjectUpdateRequest


class ProjectService:
    """Business logic for project and membership management."""

    def __init__(self, db: Session) -> None:
        self.project_repo = ProjectRepository(db)
        self.user_repo = UserRepository(db)

    def list_projects(self, user: User, page: int, page_size: int) -> tuple[list[Project], int]:
        return self.project_repo.list_for_user(user_id=user.id, page=page, page_size=page_size)

    def create_project(self, user: User, payload: ProjectCreateRequest) -> Project:
        return self.project_repo.create(
            name=payload.name,
            description=payload.description,
            owner_id=user.id,
        )

    def get_project(self, user: User, project_id: str) -> Project:
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")

        is_member = self.project_repo.is_member(project_id, user.id)
        authorize(user, "project:view", project, context={"is_member": is_member})
        return project

    def update_project(self, user: User, project_id: str, payload: ProjectUpdateRequest) -> Project:
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")

        authorize(user, "project:update", project)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return project
        return self.project_repo.update(project, updates)

    def delete_project(self, user: User, project_id: str) -> None:
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")

        authorize(user, "project:delete", project)
        self.project_repo.delete(project)

    def add_member(self, user: User, project_id: str, target_user_id: str) -> ProjectMember:
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")

        authorize(user, "project:manage_members", project)

        target_user = self.user_repo.get_by_id(target_user_id)
        if target_user is None:
            raise NotFoundError("User")

        if self.project_repo.is_member(project_id, target_user_id):
            raise ConflictError("User is already a member of this project")

        return self.project_repo.add_member(project_id, target_user_id)

    def remove_member(self, user: User, project_id: str, target_user_id: str) -> None:
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")

        authorize(user, "project:manage_members", project)

        if target_user_id == project.owner_id:
            raise ValidationDomainError("Project owner cannot be removed from the project")

        removed = self.project_repo.remove_member(project_id, target_user_id)
        if not removed:
            raise NotFoundError("Project member")
