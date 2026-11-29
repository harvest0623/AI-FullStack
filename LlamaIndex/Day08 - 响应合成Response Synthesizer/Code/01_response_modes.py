# -*- coding: utf-8 -*-
"""
文件用途：Day08 - 01 response_mode 对比
演示同一批检索节点用不同 response_mode 合成：
  refine / compact / tree_summarize / accumulate / simple_summarize
对比各模式输出结构与长度，展示差异。

场景：DataIQ 多文档总结。
运行：python 01_response_modes.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core import (
    Document,
    VectorStoreIndex,
    get_response_synthesizer,
)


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
            ("p1", "年假制度", "DataIQ 员工每年享有 15 天带薪年假，需提前三天申请。"),
            ("p2", "远程办公", "员工每周最多在家办公三天，工作时间保持在线。"),
            ("p3", "出差报销", "出差住宿每日上限 500 元，5 个工作日内报销。"),
            ("p4", "加班制度", "工作日加班可调休，法定节假日加班按 3 倍计发。"),
        ]
    ]


class ResponseModeCompare:
    """response_mode 对比演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())

    def run(self) -> None:
        question = "总结 DataIQ 公司的主要员工福利制度。"
        # 检索同一批节点（保证变量唯一），供不同模式合成
        nodes = self.index.as_retriever(similarity_top_k=4).retrieve(question)
        print(f"检索到 {len(nodes)} 个节点，question：{question}\n")

        for mode in ["refine", "compact", "tree_summarize",
                     "accumulate", "simple_summarize"]:
            synth = get_response_synthesizer(response_mode=mode)
            try:
                resp = synth.synthesize(question, nodes=nodes)
            except Exception as e:
                print(f"[{mode}] 在当前环境（MockLLM）下执行异常：{e}\n")
                continue
            text = resp.response or ""
            print(f"--- response_mode = {mode} ---")
            print(f"回答：{text}")
            print(f"（长度：{len(text)} 字符）\n")


if __name__ == "__main__":
    ResponseModeCompare().run()