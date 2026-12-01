"""Project and project member schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models.project import ProjectStatus
from app.schemas.auth import UserResponse


class ProjectCreateRequest(BaseModel):
    """Payload to create a project."""

    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)


class ProjectUpdateRequest(BaseModel):
    """Payload to update an existing project."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    status: ProjectStatus | None = None


class ProjectMemberAddRequest(BaseModel):
    """Payload to add a user to a project."""

    user_id: str = Field(..., min_length=36, max_length=36)


class ProjectMemberResponse(BaseModel):
    """Project member details."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    user_id: str
    joined_at: datetime
    user: UserResponse | None = None


class ProjectResponse(BaseModel):
    """Project summary/detail response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    status: ProjectStatus
    owner_id: str
    created_at: datetime
    updated_at: datetime
    members: list[ProjectMemberResponse] = []
