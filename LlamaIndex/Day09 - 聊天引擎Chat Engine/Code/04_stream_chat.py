# -*- coding: utf-8 -*-
"""
04_stream_chat.py - 流式聊天 (stream_chat / achat / astream_chat)

用途：展示聊天引擎的流式与异步输出，营造"打字机"体验并支撑高并发场景。
    - engine.stream_chat(query) -> streaming_response.response_gen（逐 token 输出）
    - engine.achat(query)        异步聊天（asyncio）   -> AgentChatResponse
    - engine.astream_chat(query) 异步流式             -> streaming_response

运行：python 04_stream_chat.py
"""
import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.1)
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", embed_batch_size=10)


class StreamingChatDemo:
    """流式聊天演示：打字机效果与异步调用。"""

    def build_index(self) -> VectorStoreIndex:
        docs = [
            Document(
                text=(
                    "DataIQ 每周四发布版本更新。新增功能通常先在 Intranet 公告中预览，"
                    "正式版本会处理完整的数据治理、权限、审计与回滚。"
                ),
                metadata={"file_name": "release.md"},
            ),
        ]
        nodes = SentenceSplitter(chunk_size=256, chunk_overlap=20).get_nodes_from_documents(docs)
        return VectorStoreIndex(nodes=nodes)

    def demo_stream(self) -> None:
        """流式输出（打字机效果）。"""
        engine = self.build_index().as_chat_engine(chat_mode="context")
        print("===== stream_chat 打字机效果 =====")
        stream_resp = engine.stream_chat("DataIQ 多久发一次版本更新？")
        for token in stream_resp.response_gen:  # 逐 token 消费
            print(token, end="", flush=True)
        print("\n===== 结束 =====")

    async def demo_async(self) -> None:
        """异步聊天。"""
        engine = self.build_index().as_chat_engine(chat_mode="context")
        resp = await engine.achat("介绍一下 DataIQ")
        print(f"[异步结果] {resp.response[:60]}...")

    async def demo_async_stream(self) -> None:
        """异步流式。"""
        engine = self.build_index().as_chat_engine(chat_mode="context")
        print("===== astream_chat 异步流式 =====")
        stream_resp = await engine.astream_chat("谢谢，总结一下")
        async for token in stream_resp.async_response_gen():
            print(token, end="", flush=True)
        print("\n===== 结束 =====")

    def run(self) -> None:
        self.demo_stream()
        print()
        asyncio.run(self.demo_async())
        print()
        asyncio.run(self.demo_async_stream())


if __name__ == "__main__":
    StreamingChatDemo().run()