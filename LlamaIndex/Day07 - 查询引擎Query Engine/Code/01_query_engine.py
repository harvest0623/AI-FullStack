# -*- coding: utf-8 -*-
"""
文件用途：Day07 - 01 查询引擎基础
演示 QueryEngine：
  1. index.as_query_engine() 创建查询引擎
  2. engine.query() 查询，打印 response 文本 + source_nodes 来源
  3. 查询多个问题并展示来源引用

场景：DataIQ 基础知识问答，展示回答可溯源。
运行：python 01_query_engine.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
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


def setup_settings() -> str:
    """配置 embed 与 llm，返回是否使用真实模型。"""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        from llama_index.embeddings.openai import OpenAIEmbedding
        from llama_index.llms.openai import OpenAI
        Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", api_key=api_key)
        Settings.llm = OpenAI(model="gpt-4o-mini", api_key=api_key)
        print("[model] 使用 OpenAI 在线模型\n")
        return True
    # 降级：HashEmbedding 做嵌入，MockLLM 模拟 LLM（回答为占位文本，仅演示结构）
    from llama_index.core.llms.mock import MockLLM
    Settings.embed_model = HashEmbedding()
    Settings.llm = MockLLM()
    print("[model] 未检测到 API Key，降级为 MockLLM（回答为占位文本，重点看结构）\n")
    return False


def build_docs() -> list[Document]:
    return [
        Document(text=text, metadata={"doc_id": did, "title": title})
        for did, title, text in [
            ("p1", "年假制度", "DataIQ 员工每年享有 15 天带薪年假，需提前三天在 HR 系统提交申请。"),
            ("p2", "远程办公", "员工每周最多可在家办公三天，需保持上午十点至下午四点在线。"),
            ("p3", "出差报销", "出差住宿每日上限 500 元，报销需在出差结束后五个工作日内提交。"),
        ]
    ]


class QueryEngineDemo:
    """查询引擎基础演示类。"""

    def __init__(self) -> None:
        setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())
        self.query_engine = self.index.as_query_engine(similarity_top_k=2, response_mode="compact")

    def ask(self, question: str) -> None:
        response = self.query_engine.query(question)
        print(f"问题：{question}")
        print(f"回答：{response.response}")
        print("来源（可溯源）：")
        for sn in response.source_nodes:
            print(f"  - {sn.node.metadata.get('title')} (score={sn.score:.4f})")
        print()

    def run(self) -> None:
        print("===== DataIQ 基础知识问答（来源可溯源）=====\n")
        self.ask("每年有几天带薪年假？")
        self.ask("能不能远程办公？")
        self.ask("出差住宿标准是多少？")


if __name__ == "__main__":
    QueryEngineDemo().run()