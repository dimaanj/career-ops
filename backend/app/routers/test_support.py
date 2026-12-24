from fastapi import APIRouter, Header, HTTPException, Request

from ..schemas import ResetResponse
from ..test_reset import (
    is_valid_reset_token,
    reset_database_state,
    reset_endpoint_enabled,
)

# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
router = APIRouter(tags=["test-support"])

# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
@router.post("/test/reset", response_model=ResetResponse)
def reset_test_state(
    request: Request,
    x_e2e_token: str | None = Header(default=None, alias="X-E2E-Token"),
) -> ResetResponse:
    settings = request.app.state.settings
    if not reset_endpoint_enabled(settings):
        raise HTTPException(status_code=404, detail="Not Found")
    if not is_valid_reset_token(x_e2e_token, settings.e2e_reset_token):
        raise HTTPException(status_code=403, detail="Invalid test reset token")
    reset_database_state(
        request.app.state.session_factory,
        request.app.state.rate_limiter,
    )
    return ResetResponse(status="reset")
