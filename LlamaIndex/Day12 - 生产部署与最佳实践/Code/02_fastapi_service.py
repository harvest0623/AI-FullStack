# -*- coding: utf-8 -*-
"""
02_fastapi_service.py - FastAPI 封装

用途：把 QueryEngine / ChatEngine 封装为 REST API，供生产调用。
    - GET  /health     健康检查（健康检查用）
    - POST /query      单轮问答 {"question": "..."}
    - POST /chat       多轮对话 {"messages": [{"role":"user","content":"..."}, ...]}
    - 索引在启动时预加载（避免首个请求慢）
    - 统一异常处理与优雅降级

直接运行：python 02_fastapi_service.py   （内部 uvicorn.run）
或在命令行：uvicorn 02_fastapi_service:app --reload --port 8000
"""
import os

import uvicorn
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.memory import ChatMemoryBuffer
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding


# ---------- 配置 ----------
Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.1)
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", embed_batch_size=10)


def _sample_docs() -> list[Document]:
    """生产环境应改为 SimpleDirectoryReader 加载真实文档。"""
    return [
        Document(text="DataIQ 退款政策：7 天内无理由退款，大额需复核。", metadata={"file_name": "refund.md"}),
        Document(text="DataIQ 支付方式：支付宝、微信支付、对公转账、云闪付。", metadata={"file_name": "payment.md"}),
    ]


# ---------- 启动时预加载索引 ----------
query_engine: VectorStoreIndex | None = None
chat_index: VectorStoreIndex | None = None


def build_index() -> None:
    global query_engine, chat_index
    docs = _sample_docs()
    nodes = SentenceSplitter(chunk_size=256, chunk_overlap=20).get_nodes_from_documents(docs)
    idx = VectorStoreIndex(nodes=nodes)
    query_engine = idx.as_query_engine(similarity_top_k=3)
    chat_index = idx


# ---------- 请求模型 ----------
class QueryReq(BaseModel):
    question: str = Field(..., description="用户的单轮问题")


class ChatMsg(BaseModel):
    role: str
    content: str


class ChatReq(BaseModel):
    messages: list[ChatMsg] = Field(..., description="多轮对话历史")


# ---------- 应用 ----------
app = FastAPI(title="DataIQ API", version="1.0.0")


@app.on_event("startup")
def startup() -> None:
    build_index()
    print("[startup] 索引已预加载")


@app.get("/health")
def health():
    return {"status": "ok", "index_loaded": query_engine is not None}


@app.post("/query")
def query(req: QueryReq):
    if query_engine is None:
        raise HTTPException(status_code=503, detail="索引未就绪")
    try:
        return {"answer": str(query_engine.query(req.question))}
    except Exception as e:  # 优雅降级
        raise HTTPException(status_code=500, detail=f"查询失败: {e}")


@app.post("/chat")
def chat(req: ChatReq):
    if chat_index is None:
        raise HTTPException(status_code=503, detail="索引未就绪")
    try:
        # 用请求的历史消息重建独立记忆（多用户会话隔离）
        from llama_index.core.llms import ChatMessage, MessageRole

        history = [
            ChatMessage(role=MessageRole(msg.role), content=msg.content)
            for msg in req.messages
        ]
        memory = ChatMemoryBuffer.from_defaults(
            token_limit=4000,
            chat_history=history[:-1],  # 最后一条是本次要回复的消息
        )
        engine = chat_index.as_chat_engine(chat_mode="context", memory=memory)
        answer = engine.chat(history[-1].content).response
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {e}")


if __name__ == "__main__":
    # 直接运行也能验证（命令行 uvicorn 亦可）
    uvicorn.run("02_fastapi_service:app", host="0.0.0.0", port=8000, reload=False)