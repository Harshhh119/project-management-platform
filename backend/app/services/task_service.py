"""Task service with centralized PBAC authorization."""

from sqlalchemy.orm import Session

from app.authorization.pbac import authorize
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.base import utc_now
from app.db.models.task import Task, TaskPriority, TaskStatus
from app.db.models.user import User
from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.task import TaskCreateRequest, TaskUpdateRequest


class TaskService:
    """Business logic for task management."""

    def __init__(self, db: Session) -> None:
        self.task_repo = TaskRepository(db)
        self.project_repo = ProjectRepository(db)

    def _get_project_or_404(self, project_id: str):
        project = self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("Project")
        return project

    def _validate_assignee_is_member(self, project_id: str, assignee_id: str | None) -> None:
        if assignee_id is not None and not self.project_repo.is_member(project_id, assignee_id):
            raise ValidationDomainError("Task assignee must be a member of the project")

    def list_tasks(
        self,
        user: User,
        project_id: str,
        *,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Task], int]:
        project = self._get_project_or_404(project_id)
        is_member = self.project_repo.is_member(project_id, user.id)
        authorize(user, "task:view", project, context={"is_member": is_member})

        return self.task_repo.list_by_project(
            project_id=project_id,
            status=status,
            priority=priority,
            search=search,
            page=page,
            page_size=page_size,
        )

    def create_task(self, user: User, project_id: str, payload: TaskCreateRequest) -> Task:
        project = self._get_project_or_404(project_id)
        is_member = self.project_repo.is_member(project_id, user.id)
        authorize(user, "task:create", project, context={"is_member": is_member})

        self._validate_assignee_is_member(project_id, payload.assignee_id)

        draft_task = Task(
            project_id=project_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=payload.status,
            due_date=payload.due_date,
            created_by=user.id,
            assignee_id=payload.assignee_id,
        )
        if payload.status == TaskStatus.COMPLETED:
            authorize(user, "task:complete", draft_task)

        return self.task_repo.create(
            project_id=project_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=payload.status,
            due_date=payload.due_date,
            created_by=user.id,
            assignee_id=payload.assignee_id,
            completed_at=utc_now() if payload.status == TaskStatus.COMPLETED else None,
        )

    def get_task(self, user: User, task_id: str) -> Task:
        task = self.task_repo.get_by_id(task_id)
        if task is None:
            raise NotFoundError("Task")

        is_member = self.project_repo.is_member(task.project_id, user.id)
        authorize(user, "task:view", task, context={"is_member": is_member, "project": task.project})
        return task

    def update_task(self, user: User, task_id: str, payload: TaskUpdateRequest) -> Task:
        task = self.task_repo.get_by_id(task_id)
        if task is None:
            raise NotFoundError("Task")

        authorize(user, "task:update", task, context={"project": task.project})

        updates = payload.model_dump(exclude_unset=True)
        if "assignee_id" in updates:
            self._validate_assignee_is_member(task.project_id, updates["assignee_id"])

        if updates.get("status") == TaskStatus.COMPLETED:
            authorize(
                user,
                "task:complete",
                task,
                context={"project": task.project, "effective_task_data": updates},
            )
            updates["completed_at"] = utc_now()
        elif "status" in updates and updates["status"] != TaskStatus.COMPLETED:
            updates["completed_at"] = None

        if not updates:
            return task
        return self.task_repo.update(task, updates)

    def delete_task(self, user: User, task_id: str) -> None:
        task = self.task_repo.get_by_id(task_id)
        if task is None:
            raise NotFoundError("Task")

        authorize(user, "task:delete", task, context={"project": task.project})
        self.task_repo.delete(task)
