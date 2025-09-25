from fastapi import APIRouter
from pydantic import BaseModel
from app.memory.factory import create_store

router = APIRouter()
_store = create_store()


class ResetReq(BaseModel):
    conversation_id: str


@router.post("/reset")
async def reset_conv(req: ResetReq):
    await _store.clear_conversation(req.conversation_id)
    return {"status": "cleared", "conversation_id": req.conversation_id}
