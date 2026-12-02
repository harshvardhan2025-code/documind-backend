from fastapi import APIRouter

from app.schemas import ChatRequest, ChatResponse
from app.services import rag

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    answer, sources = rag.answer_question(
        req.question, [m.model_dump() for m in req.history], req.source
    )
    return ChatResponse(answer=answer, sources=sources)
