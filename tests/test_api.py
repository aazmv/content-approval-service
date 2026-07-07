from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def create_payload() -> dict:
    return {
        "sourceType": "publication",
        "sourceId": "pub_123",
        "title": "Instagram reel draft",
        "description": "Needs final approval",
        "reviewerUserIds": ["usr_1", "usr_2"],
    }


def test_health_and_ready(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}


def test_create_and_get_request(client: TestClient) -> None:
    created = client.post(
        "/api/v1/workspaces/ws_1/approval-requests",
        json=create_payload(),
        headers=auth_headers(),
    )
    assert created.status_code == 201
    body = created.json()
    assert body["workspaceId"] == "ws_1"
    assert body["status"] == "pending"
    assert body["auditEvents"][0]["action"] == "created"

    fetched = client.get(f"/api/v1/workspaces/ws_1/approval-requests/{body['id']}", headers=auth_headers())
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]


def test_workspace_isolation(client: TestClient) -> None:
    created = client.post(
        "/api/v1/workspaces/ws_1/approval-requests",
        json=create_payload(),
        headers=auth_headers(workspace="ws_1"),
    ).json()

    forbidden = client.get(
        f"/api/v1/workspaces/ws_2/approval-requests/{created['id']}",
        headers=auth_headers(workspace="ws_1"),
    )
    assert forbidden.status_code == 403

    missing = client.get(
        f"/api/v1/workspaces/ws_2/approval-requests/{created['id']}",
        headers=auth_headers(workspace="ws_2"),
    )
    assert missing.status_code == 404


def test_idempotency_key_deduplicates_create(client: TestClient) -> None:
    headers = auth_headers() | {"Idempotency-Key": "client-key-1"}
    first = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=headers)
    second = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    listed = client.get("/api/v1/workspaces/ws_1/approval-requests", headers=auth_headers())
    assert len(listed.json()) == 1


def test_final_state_cannot_change(client: TestClient) -> None:
    request_id = client.post(
        "/api/v1/workspaces/ws_1/approval-requests",
        json=create_payload(),
        headers=auth_headers(),
    ).json()["id"]

    approved = client.post(
        f"/api/v1/workspaces/ws_1/approval-requests/{request_id}/approve",
        json={"comment": "Approved"},
        headers=auth_headers(user="usr_reviewer"),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["auditEvents"][-1]["actorUserId"] == "usr_reviewer"

    rejected = client.post(
        f"/api/v1/workspaces/ws_1/approval-requests/{request_id}/reject",
        json={"reason": "Brand tone is wrong"},
        headers=auth_headers(user="usr_reviewer"),
    )
    assert rejected.status_code == 409


def test_action_permissions(client: TestClient) -> None:
    denied = client.post(
        "/api/v1/workspaces/ws_1/approval-requests",
        json=create_payload(),
        headers=auth_headers(actions="approval:read"),
    )
    assert denied.status_code == 403


def test_sanitizes_audit_details(client: TestClient) -> None:
    request_id = client.post(
        "/api/v1/workspaces/ws_1/approval-requests",
        json=create_payload(),
        headers=auth_headers(),
    ).json()["id"]
    result = client.post(
        f"/api/v1/workspaces/ws_1/approval-requests/{request_id}/approve",
        json={"comment": "ok", "email": "person@example.com"},
        headers=auth_headers(),
    )
    assert result.status_code == 200
    assert "email" not in result.text

