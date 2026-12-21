
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.models.conversation import Conversation
from app.models.chat_message import ChatMessage
from app.schemas.chat import ChatRequest, ChatResponse

from app.services.agent.tool_setup import build_tool_registry
from app.services.agent.orchestrator import AIOrchestrator


router = APIRouter()


@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        # 1. Find or create conversation
        if request.conversation_id is not None:

            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.id == request.conversation_id,
                    Conversation.user_id == current_user.id,
                )
                .first()
            )

            if conversation is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found",
                )

        else:
            conversation = Conversation(
                title=request.message[:80],
                user_id=current_user.id,
            )

            db.add(conversation)
            db.flush()

        # 2. Retrieve previous conversation messages
        previous_messages = (
            db.query(ChatMessage)
            .filter(
                ChatMessage.conversation_id == conversation.id
            )
            .order_by(
                ChatMessage.created_at.desc(),
                ChatMessage.id.desc(),
            )
            .limit(10)
            .all()
        )

        # Restore chronological order
        previous_messages.reverse()

        conversation_history = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in previous_messages
        ]

        # 3. Build user-specific tool registry
        registry = build_tool_registry(
            db=db,
            user_id=current_user.id,
        )

        # 4. Initialize AI orchestrator
        orchestrator = AIOrchestrator(registry)

        # 5. Run AI agent
        agent_result = orchestrator.run(
            question=request.message,
            conversation_history=conversation_history,
        )

        # 6. Generate company-only answer
        company_answer = orchestrator.generate_company_answer(
            question=request.message,
            tool_results=agent_result["tool_results"],
            conversation_history=conversation_history,
        )

        # 7. Extract sources
        company_sources = agent_result["company_sources"]
        web_sources = agent_result["web_sources"]

        # 8. Determine source type
        if company_sources and web_sources:
            source_type = "company_web_and_general"

        elif company_sources:
            source_type = "company_and_general"

        elif web_sources:
            source_type = "web_and_general"

        else:
            source_type = "general"

        # 9. Construct existing ChatResponse structure
        result = {
            "question": request.message,
            "conversation_id": conversation.id,

            "company_answer": {
                "answer": company_answer,
                "sources": company_sources,
            },

            "combined_answer": {
                "answer": agent_result["answer"],
                "source_type": source_type,
                "company_sources": company_sources,
                "web_sources": web_sources,
            },
        }

        # 10. Save user message
        user_message = ChatMessage(
            conversation_id=conversation.id,
            role="user",
            content=request.message,
        )

        # 11. Save assistant message and source metadata
        assistant_message = ChatMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=agent_result["answer"],
            source_metadata={
                "company_sources": company_sources,
                "web_sources": web_sources,
            },
        )

        db.add(user_message)
        db.add(assistant_message)

        # 12. Update conversation timestamp
        conversation.updated_at = datetime.utcnow()

        # 13. Commit database changes
        db.commit()

        return result

    except HTTPException:
        db.rollback()
        raise

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat processing failed: {str(error)}",
        )
