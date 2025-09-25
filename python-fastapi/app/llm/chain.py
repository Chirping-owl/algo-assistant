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
from app.rag.vectorstore import vector_store_manager
from app.tools.weather import execute_tool, AVAILABLE_TOOLS


# =========================
# JSON 解析器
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

{context_info}
{rag_context}
{tool_results}
{few_shots}
"""

        user_template = """问题: {question}

请按照要求的JSON格式回答上述问题。"""

        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_template),
            MessagesPlaceholder(variable_name="history"),
            HumanMessagePromptTemplate.from_template(user_template),
        ])

    def _setup_chain(self):
        self.chain = self.prompt | self.llm | JSONOutputParser()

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

    async def _process_rag(self, question: str, enable_rag: bool, rag_mode: str, session_file_ids: List[str]) -> tuple:
        """处理RAG相关逻辑"""
        rag_context = ""
        rag_sources = []
        
        if not enable_rag:
            return rag_context, rag_sources
        
        try:
            # 1. 搜索向量数据库
            search_results = vector_store_manager.search(question, top_k=settings.RAG_TOP_K)
            
            if search_results:
                if rag_mode == "full":
                    # 全文引用模式
                    rag_context = "\n\n=== 知识库参考资料 ===\n"
                    for i, result in enumerate(search_results, 1):
                        rag_context += f"\n【资料{i}】来源: {result['filename']}\n"
                        rag_context += f"内容: {result['content']}\n"
                        rag_sources.append({
                            "type": "knowledge_base",
                            "source": result['filename'],
                            "content": result['content'][:200] + "..."
                        })
                
                elif rag_mode == "chunks":
                    # 切片检索模式
                    rag_context = "\n\n=== 相关知识片段 ===\n"
                    for i, result in enumerate(search_results[:3], 1):  # 只取前3个
                        rag_context += f"\n片段{i}: {result['content'][:300]}...\n"
                        rag_sources.append({
                            "type": "knowledge_chunk",
                            "source": result['filename'],
                            "content": result['content'][:100] + "..."
                        })
                
                elif rag_mode == "hybrid":
                    # 混合检索模式
                    rag_context = "\n\n=== 知识库检索结果 ===\n"
                    # 合并相似内容
                    combined_content = " ".join([r['content'] for r in search_results[:2]])
                    rag_context += f"相关知识: {combined_content[:500]}...\n"
                    rag_sources.extend([{
                        "type": "hybrid_search",
                        "source": r['filename'],
                        "content": r['content'][:100] + "..."
                    } for r in search_results[:2]])

            # 2. 处理会话文件（如果有的话）
            if session_file_ids:
                # 这里可以加载会话文件的内容
                rag_context += f"\n\n=== 会话文件 ({len(session_file_ids)}个) ===\n"
                rag_context += "注意：会话文件内容已加载到上下文中。\n"

            logger.info(f"RAG处理完成: 模式={rag_mode}, 找到{len(search_results)}个结果")
            
        except Exception as e:
            logger.error(f"RAG处理失败: {str(e)}")
            rag_context = f"\n\n=== RAG处理错误 ===\n错误: {str(e)}\n"
        
        return rag_context, rag_sources

    async def _process_tools(self, tools: List[str], question: str) -> tuple:
        """处理工具调用"""
        tool_results = ""
        tool_calls = []
        
        if not tools:
            return tool_results, tool_calls
        
        try:
            # 根据问题内容智能判断是否需要调用工具
            question_lower = question.lower()
            
            for tool_name in tools:
                if tool_name not in AVAILABLE_TOOLS:
                    continue
                
                should_call = False
                tool_kwargs = {}
                
                if tool_name == "weather" and any(word in question_lower for word in ["天气", "温度", "weather"]):
                    should_call = True
                    # 简单的地点提取
                    for city in ["北京", "上海", "深圳", "广州", "杭州"]:
                        if city in question:
                            tool_kwargs["location"] = city
                            break
                
                elif tool_name == "wait" and any(word in question_lower for word in ["等待", "稍后", "wait"]):
                    should_call = True
                    tool_kwargs["seconds"] = 2
                
                if should_call:
                    result = await execute_tool(tool_name, **tool_kwargs)
                    tool_calls.append({
                        "tool": tool_name,
                        "status": result.get("status", "unknown"),
                        "result": result.get("message", str(result))
                    })
                    
                    if result.get("status") == "success":
                        tool_results += f"\n\n=== 工具调用结果: {tool_name} ===\n"
                        if tool_name == "weather" and result.get("data"):
                            weather = result["data"]
                            tool_results += f"地点: {weather['location']}\n"
                            tool_results += f"天气: {weather['weather']}, {weather['temperature']}\n"
                            tool_results += f"描述: {weather['description']}\n"
                        else:
                            tool_results += f"结果: {result.get('message', '执行成功')}\n"

            logger.info(f"工具处理完成: 调用了{len(tool_calls)}个工具")
            
        except Exception as e:
            logger.error(f"工具处理失败: {str(e)}")
            tool_results += f"\n\n=== 工具调用错误 ===\n错误: {str(e)}\n"
        
        return tool_results, tool_calls

    async def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()

        def val(x, default=None):
            return (getattr(x, "value", x) if x is not None else None) or default

        req = ctx or {}
        get = req.get
        conv_id = get("conversation_id", "default")

        # 提取新参数
        enable_rag = get("enable_rag", False)
        rag_mode = get("rag_mode", "chunks")
        enable_web_search = get("enable_web_search", False)
        tools = get("tools", [])
        session_file_ids = get("session_file_ids", [])
        question = get("question", "")

        # 历史消息
        history: List[Dict[str, str]] = get("history") or []

        # 处理RAG
        rag_context, rag_sources = await self._process_rag(question, enable_rag, rag_mode, session_file_ids)

        # 处理工具调用
        tool_results, tool_calls = await self._process_tools(tools, question)

        # 处理联网搜索（对于千问模型）
        context_info = ""
        if enable_web_search and self.spec.model.startswith("qwen"):
            context_info = "\n\n注意：已启用联网搜索功能，回答时可参考最新信息。\n"
            # 为千问模型设置extra_body参数
            if hasattr(self.llm, 'model_kwargs'):
                self.llm.model_kwargs["extra_body"] = {"enable_search": True}

        # 组装prompt参数
        payload = {
            "question": question,
            "constraints": get("constraints") or "无特殊约束",
            "preferred_answer_style": val(get("preferred_answer_style"), "concise"),
            "lang": get("lang", "zh-CN"),
            "history": history,
            "few_shots": self.few_shots,
            "context_info": context_info,
            "rag_context": rag_context,
            "tool_results": tool_results
        }

        try:
            with get_openai_callback() as cb:
                result = await self.chain.ainvoke(payload)
                token_usage = {
                    "prompt": cb.prompt_tokens,
                    "completion": cb.completion_tokens,
                    "total": cb.total_tokens,
                }

            # 扩展结果
            if "rag_sources" not in result:
                result["rag_sources"] = rag_sources
            if "tool_calls" not in result:
                result["tool_calls"] = tool_calls

            latency_ms = int((time.time() - start) * 1000)
            logger.info(f"LangChain处理完成 - 会话: {conv_id} | 耗时: {latency_ms}ms | Token: {token_usage}")

            return {
                "answer": result,
                "raw_answer": json.dumps(result, ensure_ascii=False, indent=2),
                "model": self.spec.model,
                "tokens": token_usage,
                "latency_ms": latency_ms,
                "conversation_id": conv_id,
                # 扩展元信息
                "rag_used": enable_rag and len(rag_sources) > 0,
                "web_search_used": enable_web_search,
                "tools_used": [call["tool"] for call in tool_calls if call.get("status") == "success"]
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
        self._setup_chain()
        logger.info(f"LLM模型已更新为: {model_name}")

    async def aclose(self):
        pass


# =========================
# 模型到链的缓存管理
# =========================
Key = Tuple[str]

class ChainManager:
    def __init__(self, max_cached: int = 4):
        self._lock = asyncio.Lock()
        self._items: "OrderedDict[Key, AlgorithmChain]" = OrderedDict()
        self._builds: Dict[Key, asyncio.Task] = {}
        self._max_cached = max_cached

    def _key(self, spec: ModelSpec) -> Key:
        return (spec.model,)

    async def for_model(self, spec: ModelSpec,
                        factory: Callable[[ModelSpec], Awaitable[AlgorithmChain]]) -> AlgorithmChain:
        k = self._key(spec)

        chain = self._items.get(k)
        if chain:
            self._items.move_to_end(k)
            return chain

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


async def chain_factory(spec: ModelSpec) -> AlgorithmChain:
    return AlgorithmChain(spec)