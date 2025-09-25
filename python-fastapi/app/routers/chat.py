import time
import uuid
from fastapi import APIRouter, Request, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse, Answer, Complexity, TokenUsage, Meta, MemoryInfo, ErrorDetail
from app.memory.factory import create_store
from app.llm.chain import AlgorithmChain
from app.core.settings import settings

router = APIRouter()
_store = create_store()
_chain = AlgorithmChain()


@router.post("")
async def chat(req: ChatRequest, request: Request) -> ChatResponse:
    if not req.question.strip():
        raise HTTPException(status_code=400, detail=ErrorDetail(code="BAD_REQUEST", message="question 不能为空", trace_id=str(uuid.uuid4())).dict())

    if req.reset:
        await _store.clear_conversation(req.conversation_id)

    history = await _store.get_conversation_history(req.conversation_id)
    ctx = {
        "question": req.question,
        "constraints": req.constraints,
        "preferred_answer_style": req.preferred_answer_style,
        "need_reasoning_steps": req.need_reasoning_steps,
        "domain": req.domain,
        "lang": req.lang,
        "history": history,
        "extra": req.extra
    }

    t0 = time.time()
    try:
        result = await _chain.run(ctx)
    except Exception as e:
        raise HTTPException(status_code=502, detail=ErrorDetail(code="UPSTREAM_TIMEOUT", message=str(e), trace_id=str(uuid.uuid4())).dict())

    await _store.add_conversation_turn(req.conversation_id, req.question, result["answer"])
    latency_ms = int((time.time() - t0) * 1000)

    answer = Answer(
        final=result["answer"]["final"],
        analysis=result["answer"]["analysis"],
        complexity=Complexity(**result["answer"]["complexity"]),
        pitfalls=result["answer"].get("pitfalls", []),
        alternatives=result["answer"].get("alternatives", []),
        references=result["answer"].get("references", []),
    )
    tokens = TokenUsage(**result.get("tokens", {"prompt": 0, "completion": 0, "total": 0}))
    meta = Meta(model=result["model"], latency_ms=latency_ms, tokens=tokens)
    memory = MemoryInfo(enabled=True, window=settings.CONVERSATION_WINDOW_SIZE, size=len(history) + 1)

    return ChatResponse(conversation_id=req.conversation_id, answer=answer, meta=meta, memory=memory)
