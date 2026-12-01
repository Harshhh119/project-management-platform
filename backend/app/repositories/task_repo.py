"""Task repository with filtering, searching, and pagination."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models.task import Task, TaskPriority, TaskStatus


class TaskRepository:
    """Data access methods for Task entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, task_id: str) -> Task | None:
        stmt = select(Task).options(joinedload(Task.project)).where(Task.id == task_id)
        return self.db.scalar(stmt)

    def list_by_project(
        self,
        project_id: str,
        *,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Task], int]:
        """List tasks in a project with optional status/priority filters, search, and pagination."""
        filters = [Task.project_id == project_id]
        if status is not None:
            filters.append(Task.status == status)
        if priority is not None:
            filters.append(Task.priority == priority)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

        total_stmt = select(func.count()).select_from(Task).where(*filters)
        total = self.db.scalar(total_stmt) or 0

        stmt = (
            select(Task)
            .where(*filters)
            .order_by(Task.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        tasks = list(self.db.scalars(stmt).all())
        return tasks, total

    def create(self, **kwargs) -> Task:
        task = Task(**kwargs)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return self.get_by_id(task.id)  # type: ignore[return-value]

    def update(self, task: Task, updates: dict) -> Task:
        for key, value in updates.items():
            setattr(task, key, value)
        self.db.commit()
        return self.get_by_id(task.id)  # type: ignore[return-value]

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()
