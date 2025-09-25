import json
import time
from typing import Dict, Any, List, Optional

from langchain_openai import ChatOpenAI
from loguru import logger

from langchain.chains import LLMChain
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate, SystemMessagePromptTemplate
from langchain.schema import BaseOutputParser
from langchain_community.callbacks.manager import get_openai_callback
from langchain.schema.output_parser import OutputParserException

from app.core.settings import settings
from app.schemas.chat import ChatRequest


class JSONOutputParser(BaseOutputParser):
    """自定义JSON输出解析器"""

    def parse(self, text: str) -> Dict[str, Any]:
        """解析LLM输出为JSON格式"""
        try:
            # 尝试直接解析JSON
            if text.strip().startswith("{"):
                return json.loads(text.strip())

            # 尝试提取JSON部分
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                return json.loads(json_str)

            # 如果都失败了，返回默认结构
            logger.warning(f"无法解析为JSON，返回默认结构: {text[:100]}...")
            return self._create_default_answer(text)

        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            raise OutputParserException(f"JSON解析失败: {str(e)}")

    def _create_default_answer(self, text: str) -> Dict[str, Any]:
        """创建默认答案结构"""
        return {
            "final": text[:200] + "..." if len(text) > 200 else text,
            "analysis": "抱歉，无法提供结构化分析。原始回答：" + text[:300],
            "complexity": {
                "time": "O(?)",
                "space": "O(?)"
            },
            "pitfalls": ["请注意检查具体实现细节"],
            "alternatives": ["可考虑其他算法方案"],
            "references": []
        }

    @property
    def _type(self) -> str:
        return "json_output_parser"


class AlgorithmChain:
    """基于LangChain的算法问题处理链"""

    def __init__(self):
        self._setup_llm()
        self._setup_prompt()
        self._setup_chain()
        self._load_prompts()

    def _setup_llm(self):
        """设置LangChain LLM"""


        # 获取默认模型配置
        config = settings.get_api_config(settings.DEFAULT_MODEL)

        self.llm = ChatOpenAI(
            api_key=config["api_key"],
            base_url=config["base_url"],
            model=settings.DEFAULT_MODEL,
            temperature=0.2,
            timeout=settings.REQUEST_TIMEOUT,
            max_tokens=settings.MAX_TOKENS
        )

        logger.info(f"LangChain LLM初始化完成 - 模型: {settings.DEFAULT_MODEL}")

    def _setup_prompt(self):
        """设置LangChain提示词模板"""
        # 系统消息模板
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

{few_shots}
"""

        # 用户消息模板
        user_template = """问题: {question}

{history}

请按照要求的JSON格式回答上述问题。"""

        # 创建提示词模板
        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_template),
            HumanMessagePromptTemplate.from_template(user_template)
        ])

    def _setup_chain(self):
        """设置LangChain链"""
        output_parser = JSONOutputParser()
        self.chain = self.prompt | self.llm | output_parser

    def _load_prompts(self):
        """加载提示词文件"""
        try:
            with open("llm/prompts/system_prompt.txt", "r", encoding="utf-8") as f:
                self.system_prompt = f.read().strip()

            with open("llm/prompts/few_shots.md", "r", encoding="utf-8") as f:
                self.few_shots = f.read().strip()

            logger.info("提示词模板文件加载成功")
        except Exception as e:
            logger.warning(f"提示词模板文件加载失败: {str(e)}，使用默认模板")
            self.few_shots = ""

    async def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        运行LangChain算法分析链（异步）
        - 统一用 dict 访问
        - 兼容 Enum.value / 字符串
        - 使用 ainvoke（替代 arun）
        """
        start_time = time.time()

        # ---- 便捷函数：取值并兼容 Enum.value ----
        def val(x, default=None):
            return (getattr(x, "value", x) if x is not None else None) or default

        req = ctx or {}
        get = req.get

        conv_id = get("conversation_id", "default")
        logger.info(f"开始LangChain处理 - 会话: {conv_id}")

        # 格式化历史
        history = get("history", []) or []
        history_str = self._format_history(history) if hasattr(self, "_format_history") else ""

        # 待修改，少量例子写忘了
        few_shots = ctx.get("few_shots") or []

        # 构造链输入
        payload = {
            "question": get("question"),
            "constraints": get("constraints") or "无特殊约束",
            "preferred_answer_style": val(get("preferred_answer_style"), "concise"),
            "lang": get("lang", "zh"),
            "history": history,
            "history_str": history_str,
            "few_shots": few_shots,
        }

        # 如果你用了 RunnableWithMessageHistory，传入 configurable
        config = {"configurable": {"conversation_id": conv_id}} if conv_id else None



        try:
            # 统计 token（可选）
            with get_openai_callback() as cb:
                if config:
                    result = await self.chain.ainvoke(payload, config=config)
                else:
                    result = await self.chain.ainvoke(payload)

                token_usage = {
                    "prompt": cb.prompt_tokens,
                    "completion": cb.completion_tokens,
                    "total": cb.total_tokens,
                }

            latency_ms = int((time.time() - start_time) * 1000)
            logger.info(f"LangChain处理完成 - 会话: {conv_id} | 耗时: {latency_ms}ms | Token: {token_usage}")

            # 尽量把结果序列化为字符串（失败就退回 repr）
            try:
                raw = json.dumps(result, ensure_ascii=False, indent=2)
            except Exception:
                raw = repr(result)

            return {
                "answer": result,  # 通常为 dict/str，视你的链而定
                "raw_answer": raw,
                "model": settings.DEFAULT_MODEL,
                "tokens": token_usage,
                "latency_ms": latency_ms,
                "conversation_id": conv_id,
            }

        except OutputParserException as e:
            logger.exception("LangChain输出解析失败")
            # 抛出 400/422 语义更贴切；若你上层统一 5xx，可保留 ValueError
            raise ValueError(f"AI回复格式错误: {e}") from e

        except Exception as e:
            logger.exception("LangChain处理失败")
            msg = str(e)
            if "timeout" in msg.lower():
                # 由上游转换为 504/408；避免被网关包成 502
                raise TimeoutError(f"LangChain调用超时: {msg}") from e
            # 让上层按 500 返回结构化 JSON，避免网关 502
            raise ValueError(f"LangChain调用失败: {msg}") from e

    def _format_history(self,history) -> str:
        """
        接受多种形状的历史：
        - {"role":"user|assistant|system", "content":"..."}
        - LangChain 的 HumanMessage/AIMessage（有 .content 和 .type/.role）
        - 兜底：其他结构会被直接 str()
        输出例：
        [user] ...\n[assistant] ...
        """
        if not history:
            return ""

        # 单条也包成列表
        if not isinstance(history, list):
            history = [history]

        lines = []

        def add(role, content):
            if content is None:
                return
            s = str(content).strip()
            if s:
                lines.append(f"[{role}] {s}")

        for item in history:
            # 1) role/content 字典
            if isinstance(item, dict) and "content" in item:
                role = item.get("role") or "user"
                add(role, item.get("content"))
                continue

            # 2) LangChain BaseMessage
            role = getattr(item, "type", None) or getattr(item, "role", None)
            content = getattr(item, "content", None)
            if role and content is not None:
                add(role, content)
                continue

            # 3) 兜底
            add("user", item)

        return "\n".join(lines)

    def update_model(self, model_name: str):
        """动态更新LLM模型"""
        try:
            config = settings.get_api_config(model_name)

            self.llm = ChatOpenAI(
                openai_api_key=config["api_key"],
                openai_api_base=config["base_url"],
                model_name=model_name,
                temperature=0.2,
                request_timeout=settings.REQUEST_TIMEOUT,
                max_tokens=settings.MAX_TOKENS
            )

            # 重新设置链
            self.chain.llm = self.llm

            logger.info(f"LLM模型已更新为: {model_name}")

        except Exception as e:
            logger.error(f"更新LLM模型失败: {str(e)}")
            raise


# 全局链实例
algorithm_chain = AlgorithmChain()


def get_llm_chain() -> AlgorithmChain:
    """获取算法链实例"""
    return algorithm_chain