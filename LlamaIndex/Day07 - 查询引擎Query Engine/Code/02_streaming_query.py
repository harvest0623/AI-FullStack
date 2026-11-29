# -*- coding: utf-8 -*-
"""
文件用途：Day07 - 02 流式查询
演示流式输出：
  1. streaming=True 流式查询，response_gen 生成器逐块产出
  2. 实现打字机效果
  3. 对比非流式与流式差异

场景：DataIQ 问答的逐字输出体验。
运行：python 02_streaming_query.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
import time
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding


class HashEmbedding(BaseEmbedding):
    """无 Key 时的降级嵌入模型。"""

    def __init__(self, *args, dim: int = 16, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.dim = dim

    def _get_text_embedding(self, text: str) -> list:
        import hashlib
        return [int(hashlib.md5(f"{text}|{i}".encode()).hexdigest()[:8], 16) / (16**8)
                for i in range(self.dim)]

    def _get_query_embedding(self, query: str) -> list:
        return self._get_text_embedding(query)


def setup_settings() -> bool:
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        from llama_index.embeddings.openai import OpenAIEmbedding
        from llama_index.llms.openai import OpenAI
        Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", api_key=api_key)
        Settings.llm = OpenAI(model="gpt-4o-mini", api_key=api_key)
        return True
    from llama_index.core.llms.mock import MockLLM
    Settings.embed_model = HashEmbedding()
    Settings.llm = MockLLM()
    return False


def build_docs() -> list[Document]:
    return [
        Document(text=text, metadata={"doc_id": did, "title": title})
        for did, title, text in [
            ("p1", "年假制度", "DataIQ 员工每年享有 15 天带薪年假，需提前三天在 HR 系统提交申请。"),
            ("p2", "远程办公", "员工每周最多可在家办公三天，需保持上午十点至下午四点在线。"),
        ]
    ]


class StreamingQueryDemo:
    """流式查询演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())
        # 重要：流式需 streaming=True
        self.engine = self.index.as_query_engine(streaming=True, similarity_top_k=2)
        self.engine_norm = self.index.as_query_engine(similarity_top_k=2)

    def stream_print(self, question: str) -> None:
        print(f"流式回答「{question}」：")
        if not self.has_key:
            # 无 Key 时 MockLLM 不支持流式，降级演示：直接打印检索来源
            print("  [降级] 未配置真实 LLM，无法流式生成，改为展示检索到的上下文片段：")
            nodes = self.engine.retriever.retrieve(question)
            for nws in nodes:
                print(f"    · {nws.node.text[:30]}")
            return

        response = self.engine.query(question)
        # response_gen：生成器会**逐块**产出 token（打字机效果用 sleep+flush 模拟）
        for chunk in response.response_gen:
            print(chunk, end="", flush=True)
            time.sleep(0.02)
        print("\n[来源]")
        for sn in response.source_nodes:
            print(f"  - {sn.node.metadata.get('title')} (score={sn.score:.4f})")

    def compare(self) -> None:
        question = "年假有多少天？"
        print("===== 非流式 =====")
        resp = self.engine_norm.query(question)
        print(f"一次性返回整段文本：{resp.response}\n")
        print("===== 流式 =====")
        self.stream_print(question)

    def run(self) -> None:
        self.compare()


if __name__ == "__main__":
    StreamingQueryDemo().run()