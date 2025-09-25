import time
import uuid
from fastapi import APIRouter, Request, HTTPException

from app.schemas.chat import (
    ChatRequest, ChatResponse, Answer, Complexity, TokenUsage, Meta, MemoryInfo, ErrorDetail
)
from app.memory.factory import create_store
from app.llm.chain import ChainManager, ModelSpec, chain_factory
from app.core.settings import settings

router = APIRouter()
_store = create_store()
_manager = ChainManager(max_cached=4)

DEFAULT_MODEL = settings.DEFAULT_MODEL


@router.post("")
async def chat(req: ChatRequest, request: Request) -> ChatResponse:
    if not (req.question or "").strip():
        raise HTTPException(
            status_code=400,
            detail=ErrorDetail(code="BAD_REQUEST", message="question 不能为空", trace_id=str(uuid.uuid4())).dict()
        )

    if getattr(req, "reset", False):
        await _store.clear_conversation(req.conversation_id)

    # 解析模型（从 req.extra.model 取；没有则用默认）
    model = getattr(getattr(req, "extra", None), "model", None) or DEFAULT_MODEL

    history = await _store.get_conversation_history(req.conversation_id)

    ctx = {
        "conversation_id": req.conversation_id,
        "question": req.question,
        "constraints": req.constraints,
        "preferred_answer_style": req.preferred_answer_style,
        "need_reasoning_steps": req.need_reasoning_steps,
        "domain": req.domain,
        "lang": req.lang,
        "history": history,
        "extra": req.extra,
    }

    t0 = time.time()
    try:
        # 按模型获取（或懒加载构建）对应链
        chain = await _manager.for_model(ModelSpec(model=model), chain_factory)
        result = await chain.run(ctx)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=ErrorDetail(code="UPSTREAM_TIMEOUT", message=str(e), trace_id=str(uuid.uuid4())).dict()
        )

    # 记录对话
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
