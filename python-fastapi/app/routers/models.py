from fastapi import APIRouter
from app.core.settings import settings

router = APIRouter()


@router.get("/models")
async def list_models():
    return {"models": settings.get_available_models(), "default": settings.DEFAULT_MODEL}
