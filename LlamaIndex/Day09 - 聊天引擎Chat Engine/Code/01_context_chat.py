# -*- coding: utf-8 -*-
"""
01_context_chat.py - 上下文聊天引擎 (ContextChatEngine)

用途：演示 DataIQ 多轮知识问答。ContextChatEngine 会在每一轮用当前问题检索
索引，并结合对话记忆生成带引用的回答。这是企业知识库问答的核心场景。

核心 API：
    - index.as_chat_engine(chat_mode="context")
    - engine.chat(query) -> AgentChatResponse
    - response.response (答案文本) / response.source_nodes (引用来源)
    - engine.chat_history / engine.reset()

运行：在 .env 中配置 OPENAI_API_KEY 后：python 01_context_chat.py
"""
import os

# 从 .env 加载 API Key（默认 OLLAMA 本地模型，若用 OpenAI 请改下例）
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document


# Dyna 兼容本地/云端两种 LLM，这里统一走 OpenAI 兼容接口；可自行替换
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

# 若没有 OpenAI Key，可改用本地 Ollama（需安装 llama-index-llms-ollama）
try:
    Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.1)
    Settings.embed_model = OpenAIEmbedding(
        model="text-embedding-3-small", embed_batch_size=10
    )
except Exception as e:  # pragma: no cover
    print("OpenAI 配置失败，请检查 .env 中的 OPENAI_API_KEY：", e)
    raise SystemExit(1)


class ContextChatDemo:
    """DataIQ 上下文聊天演示：加载示例文档 -> 建索引 -> 多轮对话。"""

    def __init__(self) -> None:
        # 模拟企业知识库的几份小文档（真实场景应来自 Loader，见 Day03）
        self.docs: list[Document] = [
            Document(
                text=(
                    "DataIQ 是面向企业的知识库问答系统。它通过加载、解析、索引、"
                    "检索、合成五步，让员工用自然语言查询内部政策与流程。DataIQ "
                    "支持对接 PDF、Word、Markdown、CSV 等多种格式。"
                ),
                metadata={"file_name": "intro.md", "topic": "概述"},
            ),
            Document(
                text=(
                    "DataIQ 退款政策：订单付款后 7 天内可无理由申请退款，运费由用户承担。"
                    "退款会在审核通过后 3 个工作日内原路退回支付账户。大额订单（单笔超过 "
                    "1 万元）需要财务二次复核。"
                ),
                metadata={"file_name": "refund.md", "topic": "退款/支付"},
            ),
            Document(
                text=(
                    "DataIQ 支持的支付方式包括：支付宝、微信支付、企业银行转账和 "
                    "云闪付。对公转账需 1-2 个工作日到账。移动端优先推荐支付宝与微信。"
                ),
                metadata={"file_name": "payment.md", "topic": "支付"},
            ),
        ]

    def build_index(self) -> VectorStoreIndex:
        """解析并构建向量索引。"""
        parser = SentenceSplitter(chunk_size=256, chunk_overlap=20)
        nodes = parser.get_nodes_from_documents(self.docs)
        index = VectorStoreIndex(nodes=nodes)
        return index

    def run(self) -> None:
        index = self.build_index()
        # chat_mode="context"：每轮用 query 检索 + 记忆
        engine = index.as_chat_engine(chat_mode="context", verbose=False)

        questions = [
            "DataIQ 是什么？",
            "这是一个多轮追问，请结合上一句回答：我还能用它处理哪些格式？",
            "那退款政策是怎么规定的？",
        ]

        for q in questions:
            print(f"\n[用户] {q}")
            response = engine.chat(q)
            print(f"[助手] {response.response}")
            # 展示答案引用了哪些来源节点（提升可信度）
            sources = {
                n.node.metadata.get("file_name", "unknown")
                for n in response.source_nodes
            }
            print(f"[引用] {', '.join(sorted(sources))}")

        print("\n===== 对话历史摘要 =====")
        for msg in engine.chat_history:
            print(f"[{msg.role.value}] {msg.content[:50]}...")

        # 清空对话，开始新会话
        engine.reset()
        print(f"\nreset() 后 chat_history 长度 = {len(engine.chat_history)}")


if __name__ == "__main__":
    demo = ContextChatDemo()
    demo.run()