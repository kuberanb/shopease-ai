from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from ai_service.core.db import Connection
from ai_service.core.dependencies import get_db
from ai_service.schemas.ask import AskRequest, AskResponse
from ai_service.services.conversation_context_service import (
    ConversationNotFoundError,
)
from ai_service.services.rag_service import answer_question

DbConnection = Annotated[Connection, Depends(get_db)]

router = APIRouter(prefix="/ask", tags=["RAG"])


@router.post("/{conversation_id}", response_model=AskResponse)
async def ask_question(
    conversation_id: UUID,
    request: AskRequest,
    conn: DbConnection,
    app_request: Request,
    # The X-User-Id header stands in for the logged-in user until auth exists.
    # Then the user id will come from the verified token, not from the client.
    x_user_id: Annotated[UUID, Header()],
):
    try:
        metadata_filter = (
            {"doc_type": request.doc_type}
            if request.doc_type
            else None
        )

        result = await answer_question(
            graph=app_request.app.state.rag_graph,
            conn=conn,
            question=request.question,
            conversation_id=conversation_id,
            user_id=x_user_id,
            metadata_filter=metadata_filter,
        )

        return result

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
