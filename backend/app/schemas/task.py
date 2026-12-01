"""Task management schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models.task import TaskPriority, TaskStatus


class TaskCreateRequest(BaseModel):
    """Payload to create a task inside a project."""

    title: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: datetime | None = None
    assignee_id: str | None = Field(default=None, min_length=36, max_length=36)


class TaskUpdateRequest(BaseModel):
    """Payload to update an existing task."""

    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: datetime | None = None
    assignee_id: str | None = Field(default=None, min_length=36, max_length=36)


class TaskResponse(BaseModel):
    """Task representation returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: datetime | None
    created_by: str
    assignee_id: str | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
