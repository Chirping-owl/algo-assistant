from typing import Any
from app.core.settings import settings
from app.memory.redis_store import RedisStore
from app.memory.memory_inmem import InMemoryStore


def create_store() -> Any:
    if settings.REDIS_URL:
        return RedisStore(settings.REDIS_URL, settings.CONVERSATION_WINDOW_SIZE, settings.CONVERSATION_TTL)
    return InMemoryStore(settings.CONVERSATION_WINDOW_SIZE, settings.CONVERSATION_TTL)
