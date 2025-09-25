from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_chat_offline_demo():
    payload = {
        "conversation_id": "test-1",
        "question": "最大子数组和怎么求？",
        "constraints": "O(n)",
        "preferred_answer_style": "concise",
        "need_reasoning_steps": False,
        "domain": "algorithms",
        "lang": "zh-CN",
        "reset": True,
        "extra": {"temperature": 0.2, "top_p": 1.0, "model": "qwen3-coder-plus"}
    }
    r = client.post("/chat", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert "answer" in data and "final" in data["answer"]
