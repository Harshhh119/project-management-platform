"""API and PBAC authorization test suite."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _register_and_login(
    client: TestClient, email: str, username: str, full_name: str, password: str = "StrongPass123!"
) -> tuple[str, dict]:
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": full_name,
            "password": password,
        },
    )
    assert reg_res.status_code == 201, reg_res.text

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    data = login_res.json()["data"]
    return data["access_token"], data["user"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_auth_register_login_logout_flow(client: TestClient) -> None:
    token, user = _register_and_login(client, "alice@example.com", "alice", "Alice Smith")
    assert user["email"] == "alice@example.com"

    me_res = client.get("/api/v1/auth/me", headers=_auth_headers(token))
    assert me_res.status_code == 200
    assert me_res.json()["data"]["username"] == "alice"

    logout_res = client.post("/api/v1/auth/logout", headers=_auth_headers(token))
    assert logout_res.status_code == 200

    # Token must be rejected after logout
    revoked_res = client.get("/api/v1/auth/me", headers=_auth_headers(token))
    assert revoked_res.status_code == 401


def test_pbac_project_policies(client: TestClient) -> None:
    owner_token, _ = _register_and_login(client, "owner@example.com", "owner1", "Owner One")
    member_token, member = _register_and_login(client, "member@example.com", "member1", "Member One")
    outsider_token, _ = _register_and_login(client, "outsider@example.com", "outsider1", "Outsider One")

    # Owner creates project
    create_res = client.post(
        "/api/v1/projects",
        json={"name": "Apollo", "description": "Core platform"},
        headers=_auth_headers(owner_token),
    )
    assert create_res.status_code == 201
    project_id = create_res.json()["data"]["id"]

    # Outsider cannot view project
    assert client.get(f"/api/v1/projects/{project_id}", headers=_auth_headers(outsider_token)).status_code == 403

    # Owner adds member
    add_res = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": member["id"]},
        headers=_auth_headers(owner_token),
    )
    assert add_res.status_code == 201

    # Member can view project
    assert client.get(f"/api/v1/projects/{project_id}", headers=_auth_headers(member_token)).status_code == 200

    # Member cannot update or delete project (owner only)
    assert (
        client.patch(
            f"/api/v1/projects/{project_id}",
            json={"name": "Hacked"},
            headers=_auth_headers(member_token),
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/projects/{project_id}", headers=_auth_headers(member_token)).status_code == 403

    # Owner can update and delete project
    assert (
        client.patch(
            f"/api/v1/projects/{project_id}",
            json={"name": "Apollo v2"},
            headers=_auth_headers(owner_token),
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/projects/{project_id}", headers=_auth_headers(owner_token)).status_code == 200


def test_pbac_task_policies_and_filtering(client: TestClient) -> None:
    owner_token, _ = _register_and_login(client, "o2@example.com", "owner2", "Owner Two")
    creator_token, _ = _register_and_login(client, "c2@example.com", "creator2", "Creator Two")
    assignee_token, assignee = _register_and_login(client, "a2@example.com", "assignee2", "Assignee Two")
    other_member_token, other_member = _register_and_login(client, "m2@example.com", "member2", "Member Two")
    outsider_token, _ = _register_and_login(client, "x2@example.com", "outsider2", "Outsider Two")

    # Create project and add members
    p_res = client.post(
        "/api/v1/projects",
        json={"name": "Zeus", "description": "Task PBAC test"},
        headers=_auth_headers(owner_token),
    )
    project_id = p_res.json()["data"]["id"]

    # Helper to add members via owner
    for tok_res in [
        client.get("/api/v1/auth/me", headers=_auth_headers(creator_token)).json()["data"]["id"],
        assignee["id"],
        other_member["id"],
    ]:
        assert (
            client.post(
                f"/api/v1/projects/{project_id}/members",
                json={"user_id": tok_res},
                headers=_auth_headers(owner_token),
            ).status_code
            == 201
        )

    # Outsider cannot create task
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/tasks",
            json={"title": "Illegal Task"},
            headers=_auth_headers(outsider_token),
        ).status_code
        == 403
    )

    # Creator creates a Todo task assigned to assignee (missing description & due_date initially)
    t_res = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "Build PBAC engine",
            "priority": "High",
            "assignee_id": assignee["id"],
        },
        headers=_auth_headers(creator_token),
    )
    assert t_res.status_code == 201
    task_id = t_res.json()["data"]["id"]

    # Uninvolved project member cannot update task
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"title": "Hijacked"},
            headers=_auth_headers(other_member_token),
        ).status_code
        == 403
    )

    # Assignee cannot mark task Completed without description and due_date
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"status": "Completed"},
            headers=_auth_headers(assignee_token),
        ).status_code
        == 403
    )

    # Assignee fills required fields and marks Completed -> succeeds
    due = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    complete_res = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={
            "description": "Implemented configurable JSON PBAC rules",
            "due_date": due,
            "status": "Completed",
        },
        headers=_auth_headers(assignee_token),
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["data"]["status"] == "Completed"

    # Owner cannot delete a Completed task (must be Todo)
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=_auth_headers(owner_token)).status_code == 403

    # Creator creates a Todo task; creator cannot delete it (owner only), owner can delete it
    t2_res = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={"title": "Draft Todo task", "priority": "Low"},
        headers=_auth_headers(creator_token),
    )
    t2_id = t2_res.json()["data"]["id"]
    assert client.delete(f"/api/v1/tasks/{t2_id}", headers=_auth_headers(creator_token)).status_code == 403
    assert client.delete(f"/api/v1/tasks/{t2_id}", headers=_auth_headers(owner_token)).status_code == 200

    # Filtering, search & pagination check
    list_res = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        params={"status": "Completed", "priority": "High", "search": "PBAC", "page": 1, "page_size": 10},
        headers=_auth_headers(creator_token),
    )
    assert list_res.status_code == 200
    body = list_res.json()
    assert body["meta"]["total"] == 1
    assert body["data"][0]["id"] == task_id


def test_dashboard_stats_and_user_search(client: TestClient) -> None:
    token, user = _register_and_login(client, "dash@example.com", "dashuser", "Dash User")
    _register_and_login(client, "other@example.com", "otheruser", "Other User")

    # User search
    users_res = client.get("/api/v1/users", params={"q": "other"}, headers=_auth_headers(token))
    assert users_res.status_code == 200
    assert len(users_res.json()["data"]) == 1
    assert users_res.json()["data"][0]["username"] == "otheruser"

    # Create project + 2 tasks (1 completed, 1 todo)
    p_res = client.post(
        "/api/v1/projects",
        json={"name": "Stats Project", "description": "Metrics"},
        headers=_auth_headers(token),
    )
    project_id = p_res.json()["data"]["id"]

    due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "Done task",
            "description": "All done",
            "priority": "Medium",
            "status": "Completed",
            "due_date": due,
            "assignee_id": user["id"],
        },
        headers=_auth_headers(token),
    )
    client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={"title": "Pending task", "priority": "Low"},
        headers=_auth_headers(token),
    )

    stats_res = client.get("/api/v1/dashboard/stats", headers=_auth_headers(token))
    assert stats_res.status_code == 200
    stats = stats_res.json()["data"]
    assert stats["total_projects"] == 1
    assert stats["active_projects"] == 1
    assert stats["total_tasks"] == 2
    assert stats["completed_tasks"] == 1
    assert stats["pending_tasks"] == 1
