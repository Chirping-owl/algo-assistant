from typing import Optional, List, Dict, Literal
from pydantic import BaseModel, Field, validator


class ExtraParams(BaseModel):
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    model: Optional[str] = None
    enable_search: Optional[bool] = None  # 联网搜索开关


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
    
    # === 新增字段 ===
    enable_rag: bool = Field(default=False, description="启用本地知识库")
    rag_mode: Literal["full", "chunks", "hybrid"] = Field(default="chunks", description="RAG检索模式")
    enable_web_search: bool = Field(default=False, description="启用联网搜索")
    tools: List[str] = Field(default_factory=list, description="可调用工具列表")
    session_file_ids: List[str] = Field(default_factory=list, description="会话文件ID列表")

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

    @validator("tools")
    def _tools(cls, v):
        allowed_tools = {"weather", "wait", "calculator", "search"}
        for tool in v:
            if tool not in allowed_tools:
                raise ValueError(f"工具 '{tool}' 不在支持列表中: {allowed_tools}")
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
    # 新增：RAG和工具相关字段
    rag_sources: List[Dict[str, str]] = Field(default_factory=list, description="RAG引用来源")
    tool_calls: List[Dict[str, str]] = Field(default_factory=list, description="工具调用记录")


class TokenUsage(BaseModel):
    prompt: int = 0
    completion: int = 0
    total: int = 0


class Meta(BaseModel):
    model: str
    latency_ms: int
    tokens: TokenUsage
    # 新增：扩展信息
    rag_used: bool = False
    web_search_used: bool = False
    tools_used: List[str] = Field(default_factory=list)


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


# === 文件上传相关 ===
class FileUploadResponse(BaseModel):
    files: List[Dict[str, str]]
    message: str


class SessionFile(BaseModel):
    session_file_id: str
    filename: str
    path: str
    size: int
    upload_time: str