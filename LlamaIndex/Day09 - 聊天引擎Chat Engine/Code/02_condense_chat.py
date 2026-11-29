# -*- coding: utf-8 -*-
"""
02_condense_chat.py - 压缩问题聊天引擎 (CondenseQuestionChatEngine)

用途：演示 DataIQ 追问场景。用户用口语化、指代性的问题（如"那价格呢"）追问时，
CondenseQuestionChatEngine 会先结合历史把问题压缩成一条独立的完整查询，再做检索，
从而正确理解"那……"指向的是什么。

与传统 ContextChatEngine 对比：
    - ContextChatEngine：直接用当前问题检索，可能丢失指代上下文。
    - CondenseQuestionChatEngine：先把"历史+追问"压缩成单轮 query 再检索，更贴合追问。

核心 API：
    - index.as_chat_engine(chat_mode="condense_question")
    - engine.chat(query)

运行：python 02_condense_chat.py
"""
import os

from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.0)
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", embed_batch_size=10)


class CondenseChatDemo:
    """压缩问题聊天演示：展示追问"那价格呢"如何被解析为完整查询。"""

    def build_index(self) -> VectorStoreIndex:
        docs = [
            Document(
                text=(
                    "DataIQ 企业版定价：基础版 10 万元/年，包含 10 个并发用户与 50GB "
                    "知识库容量；专业版 30 万元/年，含 50 并发用户与 500GB 容量，并开放 "
                    "私有化部署。所有版本均含技术支持与持续升级。"
                ),
                metadata={"file_name": "pricing.md", "topic": "价格"},
            ),
            Document(
                text=(
                    "DataIQ 私有化部署要求：至少 16 核 CPU、64GB 内存、4 张 NVIDIA "
                    "GPU（用于 embedding 与推理缓存），推荐操作系统 Ubuntu 22.04。"
                ),
                metadata={"file_name": "deploy.md", "topic": "部署"},
            ),
        ]
        nodes = SentenceSplitter(chunk_size=256, chunk_overlap=20).get_nodes_from_documents(docs)
        return VectorStoreIndex(nodes=nodes)

    def run(self) -> None:
        index = self.build_index()
        engine = index.as_chat_engine(chat_mode="condense_question", verbose=True)

        # Stack 追问：第一问给出主题，第二问用指代"那……"
        stack = [
            "DataIQ 企业版收费吗？请说明各版本价格。",
            "所有版本都支持私有化部署吗？",
            "那对服务器配置有什么要求？",
        ]

        for q in stack:
            print(f"\n[用户] {q}")
            resp = engine.chat(q)
            print(f"[助手] {resp.response}")

        print("\n========== 对比 ContextChatEngine ==========")
        ck_engine = index.as_chat_engine(chat_mode="context")
        for q in stack:
            print(f"\n[用户] {q}")
            print(f"[助手] {ck_engine.chat(q).response}")


if __name__ == "__main__":
    CondenseChatDemo().run()