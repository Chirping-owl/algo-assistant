# 接口契约（FastAPI / SpringMVC）

- 统一错误体：`{ "error": { "code": "...", "message": "...", "trace_id": "..." } }`
- FastAPI：`GET /health`、`GET /models`、`POST /chat`、`POST /reset`
- Java 转发：`POST /api/ask` 原样转发 `/chat` 响应

详见根 README 与各服务 README。