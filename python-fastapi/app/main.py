import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.logging import setup_logging
from app.core.settings import settings
from app.routers import chat, models, reset
from app.utils.ids import get_request_id

setup_logging()

app = FastAPI(title="Algorithm Assistant API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    req_id = get_request_id(request)
    start = time.time()
    response: Response = await call_next(request)
    latency = int((time.time() - start) * 1000)
    response.headers["X-Request-ID"] = req_id
    response.headers["X-Process-Time"] = str(latency)
    return response


@app.get("/health")
async def health():
    return {"status": "ok", "ts": datetime.now(timezone.utc).isoformat()}


# 路由注册
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(models.router, tags=["models"])
app.include_router(reset.router, tags=["reset"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
