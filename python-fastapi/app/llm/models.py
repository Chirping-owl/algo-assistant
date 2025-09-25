from openai import OpenAI
from app.core.settings import settings


def create_client(model_name: str) -> OpenAI:
    cfg = settings.api_config_for(model_name)
    # OpenAI 兼容客户端：只要 base_url + api_key 正确即可工作
    return OpenAI(api_key=cfg.get("api_key"), base_url=cfg.get("base_url"))
