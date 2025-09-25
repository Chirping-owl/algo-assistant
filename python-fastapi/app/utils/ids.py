import uuid
import time
from fastapi import Request


def get_request_id(request: Request) -> str:
    """获取请求ID"""
    return request.headers.get("X-Request-ID") or str(uuid.uuid4())


def new_id(prefix: str = "") -> str:
    """生成新的ID"""
    return f"{prefix}{uuid.uuid4().hex}"


def new_session_file_id() -> str:
    """生成会话文件ID"""
    return new_id("sf_")


def new_conversation_id() -> str:
    """生成对话ID"""
    return new_id("conv_")


def timestamp_id(prefix: str = "") -> str:
    """生成带时间戳的ID"""
    return f"{prefix}{int(time.time())}_{uuid.uuid4().hex[:8]}"