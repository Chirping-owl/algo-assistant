from typing import List, Dict, Any
import json
import redis.asyncio as redis


class RedisStore:
    def __init__(self, url: str, window_size: int = 8, ttl: int = 86400):
        self.client = redis.from_url(url, decode_responses=True)
        self.window_size = window_size
        self.ttl = ttl

    def _key(self, conv_id: str) -> str:
        return f"conv:{conv_id}"

    async def get_conversation_history(self, conv_id: str) -> List[Dict[str, str]]:
        val = await self.client.get(self._key(conv_id))
        if not val:
            return []
        return json.loads(val)

    async def add_conversation_turn(self, conv_id: str, user_text: str, assistant_answer_json: Dict[str, Any]):
        hist = await self.get_conversation_history(conv_id)
        hist.append({"role": "user", "content": user_text})
        hist.append({"role": "assistant", "content": assistant_answer_json.get("final", "")})
        hist = hist[-2*self.window_size:]
        await self.client.set(self._key(conv_id), json.dumps(hist, ensure_ascii=False), ex=self.ttl)

    async def clear_conversation(self, conv_id: str):
        await self.client.delete(self._key(conv_id))
