import time
import uuid
from fastapi import APIRouter, Request, HTTPException
from loguru import logger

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

    # 解析模型
    model = getattr(getattr(req, "extra", None), "model", None) or DEFAULT_MODEL

    history = await _store.get_conversation_history(req.conversation_id)

    # === 扩展上下文，传递新参数 ===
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
        # 新增参数
        "enable_rag": req.enable_rag,
        "rag_mode": req.rag_mode,
        "enable_web_search": req.enable_web_search,
        "tools": req.tools,
        "session_file_ids": req.session_file_ids,
    }

    t0 = time.time()
    try:
        chain = await _manager.for_model(ModelSpec(model=model), chain_factory)
        result = await chain.run(ctx)
    except Exception as e:
        logger.exception("Chain处理失败")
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
        # 新增字段
        rag_sources=result["answer"].get("rag_sources", []),
        tool_calls=result["answer"].get("tool_calls", []),
    )
    
    tokens = TokenUsage(**result.get("tokens", {"prompt": 0, "completion": 0, "total": 0}))
    
    meta = Meta(
        model=result["model"], 
        latency_ms=latency_ms, 
        tokens=tokens,
        # 新增字段
        rag_used=result.get("rag_used", False),
        web_search_used=result.get("web_search_used", False),
        tools_used=result.get("tools_used", [])
    )
    
    memory = MemoryInfo(enabled=True, window=settings.CONVERSATION_WINDOW_SIZE, size=len(history) + 1)

    return ChatResponse(conversation_id=req.conversation_id, answer=answer, meta=meta, memory=memory)