"""Task management API endpoints."""

import math

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.task import TaskPriority, TaskStatus
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.common import APIResponse, PaginatedResponse, PaginationMeta
from app.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest
from app.services.task_service import TaskService

router = APIRouter(tags=["Tasks"])


@router.get(
    "/projects/{project_id}/tasks",
    response_model=PaginatedResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def list_project_tasks(
    project_id: str,
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TaskResponse]:
    """List, search, filter, and paginate tasks within a project."""
    tasks, total = TaskService(db).list_tasks(
        current_user,
        project_id,
        status=status_filter,
        priority=priority,
        search=search,
        page=page,
        page_size=page_size,
    )
    total_pages = math.ceil(total / page_size) if total else 0
    return PaginatedResponse(
        message="Tasks retrieved",
        data=[TaskResponse.model_validate(t) for t in tasks],
        meta=PaginationMeta(total=total, page=page, page_size=page_size, total_pages=total_pages),
    )


@router.post(
    "/projects/{project_id}/tasks",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    project_id: str,
    payload: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Create a new task inside a project (project members only)."""
    task = TaskService(db).create_task(current_user, project_id, payload)
    return APIResponse(
        message="Task created successfully",
        data=TaskResponse.model_validate(task),
    )


@router.get(
    "/tasks/{task_id}",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def get_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Retrieve a single task by ID (project members only)."""
    task = TaskService(db).get_task(current_user, task_id)
    return APIResponse(
        message="Task retrieved",
        data=TaskResponse.model_validate(task),
    )


@router.patch(
    "/tasks/{task_id}",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def update_task(
    task_id: str,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Update a task (creator or assignee only; completion requires assignee & all fields)."""
    task = TaskService(db).update_task(current_user, task_id, payload)
    return APIResponse(
        message="Task updated successfully",
        data=TaskResponse.model_validate(task),
    )


@router.delete(
    "/tasks/{task_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete a task (project owner only, and only when status is Todo)."""
    TaskService(db).delete_task(current_user, task_id)
    return APIResponse(message="Task deleted successfully", data=None)
