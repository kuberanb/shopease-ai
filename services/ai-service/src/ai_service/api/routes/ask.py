import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.sse import EventSourceResponse, format_sse_event

from ai_service.core.auth import BearerToken, CurrentCustomer
from ai_service.core.rate_limit import limit_per_minute
from ai_service.schemas.ask import ApprovalRequest, AskRequest
from ai_service.services.conversation_context_service import (
    ConversationNotFoundError,
)
from ai_service.services.supervisor_service import (
    Event,
    NothingToApproveError,
    answer_with_supervisor,
    resume_with_supervisor,
)

router = APIRouter(prefix="/ask", tags=["Support agent"])


def stream(events: AsyncIterator[Event]) -> EventSourceResponse:
    """Send each event to the browser as soon as it happens."""

    return EventSourceResponse(
        (
            format_sse_event(event=name, data_str=json.dumps(data))
            async for name, data in events
        ),
        # So no proxy keeps the events back.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{conversation_id}", dependencies=[limit_per_minute("ask")])
async def ask_question(
    conversation_id: UUID,
    request: AskRequest,
    user: CurrentCustomer,
    token: BearerToken,
    app_request: Request,
) -> EventSourceResponse:
    """Stream the answer: step, token, approval_required, blocked, done and error events."""

    assert token is not None  # CurrentCustomer already refused a missing token

    try:
        events = await answer_with_supervisor(
            graph=app_request.app.state.supervisor_graph,
            pool=app_request.app.state.pool,
            question=request.question,
            conversation_id=conversation_id,
            user_id=user.id,
            token=token.credentials,
            metadata_filter={"doc_type": request.doc_type} if request.doc_type else None,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    return stream(events)


@router.post("/{conversation_id}/approval")
async def approve_or_reject(
    conversation_id: UUID,
    request: ApprovalRequest,
    user: CurrentCustomer,
    token: BearerToken,
    app_request: Request,
) -> EventSourceResponse:
    """Approve or reject what an approval_required event asked, and stream the rest."""

    assert token is not None  # CurrentCustomer already refused a missing token

    try:
        events = await resume_with_supervisor(
            graph=app_request.app.state.supervisor_graph,
            pool=app_request.app.state.pool,
            run_id=request.run_id,
            decision=request.decision,
            conversation_id=conversation_id,
            user_id=user.id,
            token=token.credentials,
        )
    except NothingToApproveError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return stream(events)
