from typing import Optional, List, Dict
from pydantic import BaseModel, Field, validator


class ExtraParams(BaseModel):
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    model: Optional[str] = None


class ChatRequest(BaseModel):
    conversation_id: str = Field(..., description="会话ID")
    question: str = Field(..., min_length=1, max_length=4000)
    constraints: Optional[str] = Field(default=None, max_length=1000)
    preferred_answer_style: str = Field(default="concise")
    need_reasoning_steps: bool = Field(default=False)
    domain: str = Field(default="algorithms")
    lang: str = Field(default="zh-CN")
    reset: bool = Field(default=False)
    extra: Optional[ExtraParams] = Field(default_factory=ExtraParams)

    @validator("preferred_answer_style")
    def _style(cls, v):
        allowed = {"concise", "detailed", "step-by-step"}
        if v not in allowed:
            raise ValueError(f"preferred_answer_style 必须属于 {allowed}")
        return v

    @validator("lang")
    def _lang(cls, v):
        allowed = {"zh-CN", "zh-TW", "en-US"}
        if v not in allowed:
            raise ValueError(f"lang 必须属于 {allowed}")
        return v


class Complexity(BaseModel):
    time: str
    space: str


class Answer(BaseModel):
    final: str
    analysis: str
    complexity: Complexity
    pitfalls: List[str] = []
    alternatives: List[str] = []
    references: List[str] = []


class TokenUsage(BaseModel):
    prompt: int = 0
    completion: int = 0
    total: int = 0


class Meta(BaseModel):
    model: str
    latency_ms: int
    tokens: TokenUsage


class MemoryInfo(BaseModel):
    enabled: bool = True
    window: int = 8
    size: int = 0


class ChatResponse(BaseModel):
    conversation_id: str
    answer: Answer
    meta: Meta
    memory: MemoryInfo


class ErrorDetail(BaseModel):
    code: str
    message: str
    trace_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
