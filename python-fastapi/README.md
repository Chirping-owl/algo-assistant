# FastAPI（算法答疑引擎）

- 统一中间件：`X-Request-ID` 与耗时头 `X-Process-Time`
- 路由：`/health`、`/models`、`/chat`、`/reset`
- 记忆：Redis（可选）或进程内；窗口 8，TTL 24h
- RAG：默认关闭（可选启用占位）
