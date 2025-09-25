from typing import List, Optional, Dict
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # API Keys
    DASHSCOPE_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None

    DEFAULT_MODEL: str = Field(default="qwen-flash")
    OPENAI_BASE_URL: Optional[str] = None

    # Provider base urls
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    OPENAI_OFFICIAL_BASE_URL: str = "https://api.openai.com/v1"

    # Memory
    MAX_MEMORY_SIZE: int = 12
    REDIS_URL: Optional[str] = None
    CONVERSATION_WINDOW_SIZE: int = 8
    CONVERSATION_TTL: int = 86400

    # CORS
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:8080", "http://127.0.0.1:8080"])

    # MAX_TOKENS
    MAX_TOKENS: int = 1024

    # RAG相关配置
    ENABLE_RAG: bool = False
    VECTOR_STORE_PATH: str = "./data/vectorstore"
    SESSION_FILES_ROOT: str = "./data/sessions"  # 新增：会话文件存储根目录
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 200
    RAG_TOP_K: int = 5

    # Embedding配置
    EMBEDDING_MODEL: str = "text-embedding-v1"
    EMBEDDING_PROVIDER: str = "dashscope"  # dashscope, openai, local

    # Log
    LOG_LEVEL: str = "INFO"

    REQUEST_TIMEOUT: int = 300
    MAX_RETRIES: int = 3

    @property
    def EFFECTIVE_API_KEY(self) -> Optional[str]:
        """获取有效的API密钥"""
        return self.DASHSCOPE_API_KEY or self.DEEPSEEK_API_KEY or self.OPENAI_API_KEY

    def get_api_config(self, model_name: str) -> Dict[str, any]:
        """根据模型名获取API配置"""
        if model_name.startswith("qwen"):
            return {
                "api_key": self.DASHSCOPE_API_KEY or self.EFFECTIVE_API_KEY,
                "base_url": self.QWEN_BASE_URL
            }
        elif model_name.startswith("deepseek"):
            return {
                "api_key": self.DEEPSEEK_API_KEY or self.EFFECTIVE_API_KEY,
                "base_url": self.DEEPSEEK_BASE_URL
            }
        else:
            return {
                "api_key": self.OPENAI_API_KEY or self.EFFECTIVE_API_KEY,
                "base_url": self.OPENAI_BASE_URL or self.OPENAI_OFFICIAL_BASE_URL
            }

    def get_embedding_config(self) -> Dict[str, str]:
        """获取Embedding配置"""
        if self.EMBEDDING_PROVIDER == "dashscope":
            return {
                "provider": "dashscope",
                "api_key": self.DASHSCOPE_API_KEY or self.EFFECTIVE_API_KEY,
                "model": self.EMBEDDING_MODEL
            }
        elif self.EMBEDDING_PROVIDER == "openai":
            return {
                "provider": "openai",
                "api_key": self.OPENAI_API_KEY or self.EFFECTIVE_API_KEY,
                "base_url": self.OPENAI_BASE_URL or self.OPENAI_OFFICIAL_BASE_URL,
                "model": "text-embedding-ada-002"
            }
        else:
            return {"provider": "local", "model": "sentence-transformers/all-MiniLM-L6-v2"}

    def get_available_models(self) -> List[str]:
        models: List[str] = []
        if self.DASHSCOPE_API_KEY:
            models += ["qwen-flash", "qwen-plus", "qwen3-coder-plus"]
        if self.DEEPSEEK_API_KEY:
            models += ["deepseek-chat", "deepseek-reasoner"]
        if self.OPENAI_API_KEY:
            models += ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]
        return models or ["qwen3-coder-plus"]

    def api_config_for(self, model: str) -> Dict[str, Optional[str]]:
        if model.startswith("qwen"):
            return {"api_key": self.DASHSCOPE_API_KEY, "base_url": self.QWEN_BASE_URL, "provider": "qwen"}
        if model.startswith("deepseek"):
            return {"api_key": self.DEEPSEEK_API_KEY, "base_url": self.DEEPSEEK_BASE_URL, "provider": "deepseek"}
        base_url = self.OPENAI_BASE_URL or self.OPENAI_OFFICIAL_BASE_URL
        return {"api_key": self.OPENAI_API_KEY, "base_url": base_url, "provider": "openai"}

    class Config:
        env_file = ".env"


settings = Settings()