"""Centralized Policy-Based Access Control (PBAC) engine.

Authorization rules are loaded from a configurable JSON policy file rather than
hardcoded in controllers or services, and evaluated via `authorize(user, action, resource)`.
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.exceptions import AuthorizationError
from app.db.models.project import Project
from app.db.models.task import Task
from app.db.models.user import User

ConditionEvaluator = Callable[[User, Any, dict[str, Any], dict[str, Any]], bool]


def _resolve_project(resource: Any, context: dict[str, Any]) -> Project | None:
    if isinstance(resource, Project):
        return resource
    if isinstance(resource, Task):
        return context.get("project") or getattr(resource, "project", None)
    return context.get("project")


def _eval_is_project_owner(
    user: User, resource: Any, context: dict[str, Any], _params: dict[str, Any]
) -> bool:
    project = _resolve_project(resource, context)
    return project is not None and project.owner_id == user.id


def _eval_is_project_member(
    user: User, resource: Any, context: dict[str, Any], _params: dict[str, Any]
) -> bool:
    if "is_member" in context:
        return bool(context["is_member"])
    project = _resolve_project(resource, context)
    if project is None:
        return False
    if project.owner_id == user.id:
        return True
    return any(member.user_id == user.id for member in getattr(project, "members", []))


def _eval_is_task_creator(
    user: User, resource: Any, _context: dict[str, Any], _params: dict[str, Any]
) -> bool:
    return isinstance(resource, Task) and resource.created_by == user.id


def _eval_is_task_assignee(
    user: User, resource: Any, _context: dict[str, Any], _params: dict[str, Any]
) -> bool:
    return isinstance(resource, Task) and resource.assignee_id == user.id


def _eval_task_status_equals(
    _user: User, resource: Any, _context: dict[str, Any], params: dict[str, Any]
) -> bool:
    if not isinstance(resource, Task):
        return False
    current_status = resource.status.value if hasattr(resource.status, "value") else str(resource.status)
    return current_status == params.get("value")


def _eval_task_has_assignee(
    _user: User, resource: Any, context: dict[str, Any], _params: dict[str, Any]
) -> bool:
    if not isinstance(resource, Task):
        return False
    effective = context.get("effective_task_data", {})
    assignee_id = effective.get("assignee_id", resource.assignee_id)
    return assignee_id is not None


def _eval_task_required_fields_complete(
    _user: User, resource: Any, context: dict[str, Any], params: dict[str, Any]
) -> bool:
    if not isinstance(resource, Task):
        return False
    effective = context.get("effective_task_data", {})
    required_fields: list[str] = params.get(
        "fields", ["title", "description", "priority", "due_date", "assignee_id"]
    )
    for field in required_fields:
        value = effective[field] if field in effective else getattr(resource, field, None)
        if value is None:
            return False
        if isinstance(value, str) and not value.strip():
            return False
    return True


CONDITION_REGISTRY: dict[str, ConditionEvaluator] = {
    "is_project_owner": _eval_is_project_owner,
    "is_project_member": _eval_is_project_member,
    "is_task_creator": _eval_is_task_creator,
    "is_task_assignee": _eval_is_task_assignee,
    "task_status_equals": _eval_task_status_equals,
    "task_has_assignee": _eval_task_has_assignee,
    "task_required_fields_complete": _eval_task_required_fields_complete,
}


class PolicyEngine:
    """Loads PBAC policies from JSON and evaluates action permissions."""

    def __init__(self, policy_path: str | Path | None = None) -> None:
        self.policy_path = Path(policy_path or settings.PBAC_POLICY_PATH)
        self._policies: dict[str, Any] = self._load_policies()

    def _load_policies(self) -> dict[str, Any]:
        with self.policy_path.open("r", encoding="utf-8") as fp:
            data = json.load(fp)
        return data.get("policies", {})

    def reload(self) -> None:
        """Reload policies from disk without restarting the service."""
        self._policies = self._load_policies()

    def authorize(
        self,
        user: User,
        action: str,
        resource: Any,
        context: dict[str, Any] | None = None,
    ) -> None:
        """Evaluate whether `user` is permitted to perform `action` on `resource`.

        Raises:
            AuthorizationError: If the action is unknown or any required policy fails.
        """
        policy = self._policies.get(action)
        if policy is None:
            raise AuthorizationError(f"No PBAC policy configured for action '{action}'")

        ctx = context or {}
        conditions = policy.get("conditions", [])
        match_mode = policy.get("match", "all")

        results: list[bool] = []
        for condition in conditions:
            rule_name = condition.get("rule")
            evaluator = CONDITION_REGISTRY.get(rule_name)
            if evaluator is None:
                raise AuthorizationError(f"Unknown PBAC condition rule '{rule_name}'")
            results.append(evaluator(user, resource, ctx, condition))

        allowed = all(results) if match_mode == "all" else any(results)
        if not allowed:
            raise AuthorizationError(
                policy.get("deny_message", f"Access denied for action '{action}'")
            )


policy_engine = PolicyEngine()


def authorize(
    user: User,
    action: str,
    resource: Any,
    context: dict[str, Any] | None = None,
) -> None:
    """Centralized PBAC authorization entry point."""
    policy_engine.authorize(user=user, action=action, resource=resource, context=context)
