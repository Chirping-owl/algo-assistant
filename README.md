# 算法问题答疑系统（algo-assistant）

FastAPI（Python）作为算法答疑引擎 + Spring Boot（Java）作为网关与简易前端静态页。

> 运行要求：Python 3.10+，Java 17+，pip / Maven 可用。Redis 可选（未配置则自动降级为进程内记忆）。

## 快速开始

### 1) 启动 Python FastAPI
```bash
cd python-fastapi
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # 按需填写 API Key / Base URL / 模型名
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2) 启动 Java Spring Boot
```bash
cd java-backend
./mvnw spring-boot:run  # Windows: mvnw.cmd spring-boot:run
```

### 3) 打开页面
- Java 网关静态页：http://localhost:8080
- FastAPI 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 如何运行（生产建议）
- 配置 `python-fastapi/.env` 中的 `DEFAULT_MODEL`、`OPENAI_BASE_URL` 与对应的 `{PROVIDER}_API_KEY`（占位符值务必替换）。
- Java 端配置 `java-backend/src/main/resources/application.yml` 的 `fastapi.base-url` 指向 Python 服务地址。
- 如果需要持久化对话记忆，部署 Redis 并设置 `REDIS_URL`。

## CLI & API 示例

- **调用 Chat（curl）**：
```bash
curl -X POST http://localhost:8000/chat   -H "Content-Type: application/json"   -d '{
    "conversation_id": "demo-uuid",
    "question": "给定一个数组，如何在 O(n) 时间内找到最大子数组和？",
    "constraints": "数组长度<=1e5",
    "preferred_answer_style": "concise",
    "need_reasoning_steps": false,
    "domain": "algorithms",
    "lang": "zh-CN",
    "reset": false,
    "extra": {"temperature":0.2,"top_p":1.0,"model":"qwen3-coder-plus"}
  }'
```

- **Java 网关转发**（浏览器页面上的“提交”按钮即调用 `/api/ask`）。

## 我需要手动修改的地方
- `python-fastapi/.env`：
  - `DASHSCOPE_API_KEY` / `DEEPSEEK_API_KEY` / `OPENAI_API_KEY`
  - `OPENAI_BASE_URL`（根据提供商设置为其兼容地址）
  - `DEFAULT_MODEL`
  - `REDIS_URL`（如需 Redis 记忆）
- `java-backend/src/main/resources/application.yml`：
  - `fastapi.base-url`（Python 服务地址）
  - `cors.allowed-origins`（允许的前端域名）

## 常见问题
- **没有 Key 能运行吗？** 可以，仅 `/health`、`/models` 可正常返回；`/chat` 会返回占位的离线演示结果。
- **跨域报错？** 请检查 Python 的 CORS 白名单和 Java 的 CORS 配置是否一致。

## 目录说明
- `python-fastapi/`：FastAPI 应用（核心 LLM 调用与记忆/RAG 框架）。
- `java-backend/`：Spring Boot + SpringMVC 网关与静态前端。
- `docs/` 与 `docker/`：说明文档与容器化（已提供最小可运行版本）。

