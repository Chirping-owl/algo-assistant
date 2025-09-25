import time
from typing import List, Dict, Any


class InMemoryStore:
    def __init__(self, window_size: int = 8, ttl: int = 86400):
        self.window_size = window_size
        self.ttl = ttl
        self.store: Dict[str, Dict[str, Any]] = {}

    async def get_conversation_history(self, conv_id: str) -> List[Dict[str, str]]:
        now = time.time()
        data = self.store.get(conv_id)
        if not data or (now - data["ts"] > self.ttl):
            return []
        return data["history"]

    async def add_conversation_turn(self, conv_id: str, user_text: str, assistant_answer_json: Dict[str, Any]):
        hist = await self.get_conversation_history(conv_id)
        hist.append({"role": "user", "content": user_text})
        hist.append({"role": "assistant", "content": assistant_answer_json.get("final", "")})
        # 裁剪窗口
        self.store[conv_id] = {"ts": time.time(), "history": hist[-2*self.window_size:]}

    async def clear_conversation(self, conv_id: str):
        self.store.pop(conv_id, None)
