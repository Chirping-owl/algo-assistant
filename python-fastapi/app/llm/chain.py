import json
import time
import asyncio
from collections import OrderedDict
from dataclasses import dataclass
from typing import Dict, Any, Optional, Tuple, Callable, Awaitable, List

from langchain_openai import ChatOpenAI
from loguru import logger
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate, SystemMessagePromptTemplate, MessagesPlaceholder
from langchain.schema import BaseOutputParser
from langchain_community.callbacks.manager import get_openai_callback
from langchain.schema.output_parser import OutputParserException

from app.core.settings import settings


# =========================
# JSON 解析器（保持你的实现）
# =========================
class JSONOutputParser(BaseOutputParser):
    def parse(self, text: str) -> Dict[str, Any]:
        try:
            if text.strip().startswith("{"):
                return json.loads(text.strip())
            import re
            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                return json.loads(json_str)
            logger.warning(f"无法解析为JSON，返回默认结构: {text[:100]}...")
            return self._create_default_answer(text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            raise OutputParserException(f"JSON解析失败: {str(e)}")

    def _create_default_answer(self, text: str) -> Dict[str, Any]:
        return {
            "final": text[:200] + "..." if len(text) > 200 else text,
            "analysis": "抱歉，无法提供结构化分析。原始回答：" + text[:300],
            "complexity": {"time": "O(?)", "space": "O(?)"},
            "pitfalls": ["请注意检查具体实现细节"],
            "alternatives": ["可考虑其他算法方案"],
            "references": [],
        }

    @property
    def _type(self) -> str:
        return "json_output_parser"


# =========================
# 单模型链
# =========================
@dataclass(frozen=True)
class ModelSpec:
    model: str


class AlgorithmChain:
    """针对一个具体模型的链实例"""

    def __init__(self, spec: ModelSpec):
        self.spec = spec
        self._setup_llm(spec.model)
        self._setup_prompt()
        self._setup_chain()
        self._load_prompts()

    # --- LLM ---
    def _setup_llm(self, model_name: str):
        cfg = settings.get_api_config(model_name)
        self.llm = ChatOpenAI(
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            model=model_name,
            temperature=0.2,
            timeout=settings.REQUEST_TIMEOUT,
            max_tokens=settings.MAX_TOKENS,
        )
        logger.info(f"LangChain LLM 初始化完成 - 模型: {model_name}")

    # --- Prompt（改为 MessagesPlaceholder 托管历史）---
    def _setup_prompt(self):
        system_template = """你是一个专业的算法问题答疑助手。请严格按照以下JSON格式回答，不要输出其他内容：

{{
  "final": "简洁的最终答案",
  "analysis": "详细的分析和思路",
  "complexity": {{
    "time": "时间复杂度",
    "space": "空间复杂度"
  }},
  "pitfalls": ["注意事项1", "注意事项2"],
  "alternatives": ["替代方案1"],
  "references": []
}}

语言要求: {lang}
回答风格: {preferred_answer_style}
约束条件: {constraints}
少量样例: {few_shots}
"""
        # 用户消息里不再插入 {history}/{history_str}，历史由 MessagesPlaceholder 注入
        user_template = """问题: {question}

请按照要求的JSON格式回答上述问题。"""

        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_template),
            MessagesPlaceholder(variable_name="history"),  # 直接接收 [{role, content}] 列表
            HumanMessagePromptTemplate.from_template(user_template),
        ])

    # --- Chain ---
    def _setup_chain(self):
        self.chain = self.prompt | self.llm | JSONOutputParser()

    # --- 额外提示词 ---
    def _load_prompts(self):
        try:
            with open("llm/prompts/system_prompt.txt", "r", encoding="utf-8") as f:
                self.system_prompt = f.read().strip()
            with open("llm/prompts/few_shots.md", "r", encoding="utf-8") as f:
                self.few_shots = f.read().strip()
            logger.info("提示词模板文件加载成功")
        except Exception as e:
            logger.warning(f"提示词模板文件加载失败: {str(e)}，使用默认模板")
            self.few_shots = ""

    # --- Run ---
    async def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()

        def val(x, default=None):
            return (getattr(x, "value", x) if x is not None else None) or default

        req = ctx or {}
        get = req.get
        conv_id = get("conversation_id", "default")

        # 历史：直接要求是 [{role, content}]，没有就用 []
        history: List[Dict[str, str]] = get("history") or []

        few_shots = get("few_shots") or ""

        payload = {
            "question": get("question"),
            "constraints": get("constraints") or "无特殊约束",
            "preferred_answer_style": val(get("preferred_answer_style"), "concise"),
            "lang": get("lang", "zh"),
            "history": history,        # 直接给 MessagesPlaceholder
            "few_shots": few_shots,
        }

        # 在进入链前做一次变量校验（能快速暴露缺字段）
        _ = self.prompt.format_prompt(**payload)

        try:
            with get_openai_callback() as cb:
                result = await self.chain.ainvoke(payload)
                token_usage = {
                    "prompt": cb.prompt_tokens,
                    "completion": cb.completion_tokens,
                    "total": cb.total_tokens,
                }

            latency_ms = int((time.time() - start) * 1000)
            logger.info(f"LangChain处理完成 - 会话: {conv_id} | 耗时: {latency_ms}ms | Token: {token_usage}")

            try:
                raw = json.dumps(result, ensure_ascii=False, indent=2)
            except Exception:
                raw = repr(result)

            return {
                "answer": result,
                "raw_answer": raw,
                "model": self.spec.model,
                "tokens": token_usage,
                "latency_ms": latency_ms,
                "conversation_id": conv_id,
            }

        except OutputParserException as e:
            logger.exception("LangChain输出解析失败")
            raise ValueError(f"AI回复格式错误: {e}") from e
        except Exception as e:
            logger.exception("LangChain处理失败")
            msg = str(e)
            if "timeout" in msg.lower():
                raise TimeoutError(f"LangChain调用超时: {msg}") from e
            raise ValueError(f"LangChain调用失败: {msg}") from e

    # 如需手动切模型，保持一致的参数名
    def update_model(self, model_name: str):
        cfg = settings.get_api_config(model_name)
        self.llm = ChatOpenAI(
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            model=model_name,
            temperature=0.2,
            timeout=settings.REQUEST_TIMEOUT,
            max_tokens=settings.MAX_TOKENS,
        )
        # 重新装到链里（对于 | 运算符拼的链，重建更稳）
        self._setup_chain()
        logger.info(f"LLM模型已更新为: {model_name}")

    async def aclose(self):
        # 若有需要在此回收资源
        pass


# =========================
# 模型到链的缓存管理（协程安全 + LRU）
# =========================
Key = Tuple[str]  # 目前仅用模型名做键，后续可扩展更多维度

class ChainManager:
    def __init__(self, max_cached: int = 4):
        self._lock = asyncio.Lock()
        self._items: "OrderedDict[Key, AlgorithmChain]" = OrderedDict()
        self._builds: Dict[Key, asyncio.Task] = {}  # Promise cache
        self._max_cached = max_cached

    def _key(self, spec: ModelSpec) -> Key:
        return (spec.model,)

    async def for_model(self, spec: ModelSpec,
                        factory: Callable[[ModelSpec], Awaitable[AlgorithmChain]]) -> AlgorithmChain:
        k = self._key(spec)

        # 快路径
        chain = self._items.get(k)
        if chain:
            self._items.move_to_end(k)
            return chain

        # 慢路径：加锁 + 双检 + Promise cache
        async with self._lock:
            chain = self._items.get(k)
            if chain:
                self._items.move_to_end(k)
                return chain

            task = self._builds.get(k)
            if not task:
                task = asyncio.create_task(factory(spec))
                self._builds[k] = task
            try:
                chain = await task
            except Exception:
                self._builds.pop(k, None)
                raise
            else:
                self._builds.pop(k, None)
                self._items[k] = chain
                self._items.move_to_end(k)
                while len(self._items) > self._max_cached:
                    old_k, old_chain = self._items.popitem(last=False)
                    try:
                        if hasattr(old_chain, "aclose"):
                            await old_chain.aclose()
                    except Exception:
                        pass
                return chain


# 一个默认的工厂函数
async def chain_factory(spec: ModelSpec) -> AlgorithmChain:
    return AlgorithmChain(spec)
