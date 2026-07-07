from fastapi import Depends, FastAPI, Header, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditAction
from app.schemas import ApprovalCreate, ApprovalResponse, ApproveRequest, CancelRequest, RejectRequest
from app.security import AuthContext, get_auth_context
from app.service import create_request, decide_request, get_request_or_404, list_requests

app = FastAPI(title="approval-service", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.post(
    "/api/v1/workspaces/{workspace_id}/approval-requests",
    response_model=ApprovalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_approval_request(
    workspace_id: str,
    payload: ApprovalCreate,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:create")
    result = create_request(db, workspace_id, auth.user_id, payload, idempotency_key)
    if idempotency_key and result.idempotency_key == idempotency_key:
        response.headers["Idempotency-Key"] = idempotency_key
    return result


@app.get("/api/v1/workspaces/{workspace_id}/approval-requests", response_model=list[ApprovalResponse])
def get_approval_requests(
    workspace_id: str,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:read")
    return list_requests(db, workspace_id)


@app.get("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}", response_model=ApprovalResponse)
def get_approval_request(
    workspace_id: str,
    request_id: str,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:read")
    return get_request_or_404(db, workspace_id, request_id)


@app.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/approve", response_model=ApprovalResponse)
def approve_request(
    workspace_id: str,
    request_id: str,
    payload: ApproveRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:decide")
    return decide_request(db, workspace_id, request_id, auth.user_id, AuditAction.approved, comment=payload.comment)


@app.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/reject", response_model=ApprovalResponse)
def reject_request(
    workspace_id: str,
    request_id: str,
    payload: RejectRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:decide")
    return decide_request(db, workspace_id, request_id, auth.user_id, AuditAction.rejected, reason=payload.reason)


@app.post("/api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/cancel", response_model=ApprovalResponse)
def cancel_request(
    workspace_id: str,
    request_id: str,
    payload: CancelRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_auth_context),
):
    auth.require_workspace(workspace_id)
    auth.require_action("approval:cancel")
    return decide_request(db, workspace_id, request_id, auth.user_id, AuditAction.canceled, reason=payload.reason)

