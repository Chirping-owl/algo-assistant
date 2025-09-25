# 测试用例（摘选）
- `GET /health` 返回 `{"status":"ok", ...}`
- `GET /models` 返回默认模型与列表
- `POST /chat`：无 API Key 时返回离线演示 JSON；有 Key 时返回真实 LLM JSON
- Java `/api/ping` 返回 OK；`/api/ask` 能转发并返回 JSON
