# -*- coding: utf-8 -*-
"""
04_best_practices.py - 综合最佳实践示例（板块收官综合实践）

用途：整合 Day01-Day11 的全部知识，构建一个 DataIQ 的完整生产级示例，把整条链路
串起来：
    Settings 配置 → 文档加载 → 节点解析 → 向量索引（持久化/读取）→ 检索
    → 查询引擎 → 聊天引擎 → FastAPI 封装（/query /chat /health）
    + 配置管理(JSON) + LLM 响应缓存 + 错误重试 + 容错降级

可作为真正生产项目的起点骨架。运行：python 04_best_practices.py（启动 FastAPI）
"""
import hashlib
import json
import os
import time
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding


# ======================= 配置管理（模拟 config.json） =======================
CONFIG_PATH = Path("dataiq_config.json")


def load_app_config() -> dict:
    default = {
        "llm_model": "gpt-4o-mini",
        "temperature": 0.1,
        "embed_model": "text-embedding-3-small",
        "chunk_size": 256,
        "chunk_overlap": 20,
        "top_k": 3,
        "cache_ttl_s": 3600,
    }
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    CONFIG_PATH.write_text(json.dumps(default, ensure_ascii=False, indent=2), encoding="utf-8")
    return default


_CONFIG = load_app_config()

# 全局 Settings 统一配置（Day01 / Day12）
Settings.llm = OpenAI(model=_CONFIG["llm_model"], temperature=_CONFIG["temperature"])
Settings.embed_model = OpenAIEmbedding(model=_CONFIG["embed_model"], embed_batch_size=10)


# ======================= 索引构建（Day04/05，含持久化目录） =======================
INDEX_DIR = Path("storage/vector_store")
MEMORY_DOCS = [
    Document(text="DataIQ 退款政策：7 天内无理由退款，大额需财务复核。", metadata={"file_name": "refund.md"}),
    Document(text="DataIQ 支付方式：支付宝、微信支付、对公转账、云闪付。", metadata={"file_name": "payment.md"}),
]


def build_or_load_index() -> VectorStoreIndex:
    """优先读取持久化索引，否则构建并写入（索引缓存）。"""
    if (INDEX_DIR / "docstore.json").exists():
        return VectorStoreIndex.load_from_disk(str(INDEX_DIR))
    parser = SentenceSplitter(chunk_size=_CONFIG["chunk_size"], chunk_overlap=_CONFIG["chunk_overlap"])
    nodes = parser.get_nodes_from_documents(MEMORY_DOCS)
    index = VectorStoreIndex(nodes=nodes)
    index.storage_context.persist(persist_dir=str(INDEX_DIR))
    return index


# ======================= LLM 响应缓存（降本提速） ======================= #
class LLMCache:
    """简单的按问题哈希的响应缓存（可替换为 Redis）。"""

    def __init__(self, ttl: int = 3600):
        self._store: dict[str, tuple[float, str]] = {}
        self._ttl = ttl

    def get(self, question: str) -> str | None:
        key = hashlib.sha256(question.encode()).hexdigest()
        hit = self._store.get(key)
        if hit and time.time() - hit[0] < self._ttl:
            return hit[1]
        return None

    def set(self, question: str, answer: str) -> None:
        key = hashlib.sha256(question.encode()).hexdigest()
        self._store[key] = (time.time(), answer)

    def stats(self):
        return {"entries": len(self._store)}


cache = LLMCache(ttl=_CONFIG["cache_ttl_s"])


# ======================= 容错与重试 ======================= #
def robust_query(query_engine, question: str, max_retry: int = 2) -> str:
    """指数退避重试 + 降级。"""
    cached = cache.get(question)
    if cached is not None:
        return cached
    for attempt in range(max_retry + 1):
        try:
            answer = str(query_engine.query(question))
            cache.set(question, answer)
            return answer
        except Exception as e:
            if attempt == max_retry:
                return f"[降级] 查询失败，请稍后重试（{e}）"
            time.sleep(0.5 * (2 ** attempt))
    return "[降级] 未获得答案"  # pragma: no cover


# ======================= FastAPI 封装 ======================= #
query_engine = None


class QueryReq(BaseModel):
    question: str


def create_app() -> FastAPI:
    global query_engine
    idx = build_or_load_index()           # 索引预加载（持久化读取）
    query_engine = idx.as_query_engine(similarity_top_k=_CONFIG["top_k"])

    app = FastAPI(title="DataIQ 生产示例", version="1.0.0")

    @app.get("/health")
    def health():
        return {"status": "ok", "index_ready": query_engine is not None,
                "cache": cache.stats()}

    @app.post("/query")
    def query(req: QueryReq):
        if query_engine is None:
            raise HTTPException(503, "索引未就绪")
        return {"answer": robust_query(query_engine, req.question)}

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run("04_best_practices:app", host="0.0.0.0", port=8000, reload=False)