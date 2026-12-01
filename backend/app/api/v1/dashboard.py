"""Dashboard statistics API endpoint."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.project import Project, ProjectStatus
from app.db.models.project_member import ProjectMember
from app.db.models.task import Task, TaskStatus
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.common import APIResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class DashboardStatsResponse(BaseModel):
    """Aggregated project and task statistics for the authenticated user."""

    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int


@router.get(
    "/stats",
    response_model=APIResponse[DashboardStatsResponse],
    status_code=status.HTTP_200_OK,
)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> APIResponse[DashboardStatsResponse]:
    """Compute project and task statistics across projects the user belongs to."""
    member_project_ids = select(ProjectMember.project_id).where(
        ProjectMember.user_id == current_user.id
    )
    accessible_projects = select(Project.id).where(
        or_(Project.owner_id == current_user.id, Project.id.in_(member_project_ids))
    )

    total_projects = (
        db.scalar(select(func.count()).select_from(Project).where(Project.id.in_(accessible_projects)))
        or 0
    )
    active_projects = (
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.id.in_(accessible_projects), Project.status == ProjectStatus.ACTIVE)
        )
        or 0
    )
    total_tasks = (
        db.scalar(select(func.count()).select_from(Task).where(Task.project_id.in_(accessible_projects)))
        or 0
    )
    completed_tasks = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.project_id.in_(accessible_projects), Task.status == TaskStatus.COMPLETED)
        )
        or 0
    )
    pending_tasks = total_tasks - completed_tasks

    return APIResponse(
        message="Dashboard statistics retrieved",
        data=DashboardStatsResponse(
            total_projects=total_projects,
            active_projects=active_projects,
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            pending_tasks=pending_tasks,
        ),
    )
