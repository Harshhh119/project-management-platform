"""Project management API endpoints."""

import math

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.common import APIResponse, PaginatedResponse, PaginationMeta
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectMemberAddRequest,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdateRequest,
)
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get(
    "",
    response_model=PaginatedResponse[ProjectResponse],
    status_code=status.HTTP_200_OK,
)
def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProjectResponse]:
    """List projects where the authenticated user is a member or owner."""
    projects, total = ProjectService(db).list_projects(current_user, page=page, page_size=page_size)
    total_pages = math.ceil(total / page_size) if total else 0
    return PaginatedResponse(
        message="Projects retrieved",
        data=[ProjectResponse.model_validate(p) for p in projects],
        meta=PaginationMeta(total=total, page=page, page_size=page_size, total_pages=total_pages),
    )


@router.post(
    "",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    payload: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Create a new project owned by the current user."""
    project = ProjectService(db).create_project(current_user, payload)
    return APIResponse(
        message="Project created successfully",
        data=ProjectResponse.model_validate(project),
    )


@router.get(
    "/{project_id}",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_200_OK,
)
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Retrieve project details (requires project membership)."""
    project = ProjectService(db).get_project(current_user, project_id)
    return APIResponse(
        message="Project retrieved",
        data=ProjectResponse.model_validate(project),
    )


@router.patch(
    "/{project_id}",
    response_model=APIResponse[ProjectResponse],
    status_code=status.HTTP_200_OK,
)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectResponse]:
    """Update project details (owner only)."""
    project = ProjectService(db).update_project(current_user, project_id, payload)
    return APIResponse(
        message="Project updated successfully",
        data=ProjectResponse.model_validate(project),
    )


@router.delete(
    "/{project_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete a project (owner only)."""
    ProjectService(db).delete_project(current_user, project_id)
    return APIResponse(message="Project deleted successfully", data=None)


@router.post(
    "/{project_id}/members",
    response_model=APIResponse[ProjectMemberResponse],
    status_code=status.HTTP_201_CREATED,
)
def add_project_member(
    project_id: str,
    payload: ProjectMemberAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[ProjectMemberResponse]:
    """Add a member to a project (owner only)."""
    member = ProjectService(db).add_member(current_user, project_id, payload.user_id)
    return APIResponse(
        message="Member added to project",
        data=ProjectMemberResponse.model_validate(member),
    )


@router.delete(
    "/{project_id}/members/{user_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
)
def remove_project_member(
    project_id: str,
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Remove a member from a project (owner only)."""
    ProjectService(db).remove_member(current_user, project_id, user_id)
    return APIResponse(message="Member removed from project", data=None)
