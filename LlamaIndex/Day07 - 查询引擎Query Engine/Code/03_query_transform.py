# -*- coding: utf-8 -*-
"""
文件用途：Day07 - 03 查询转换 Query Transform
演示查询转换增强复杂查询：
  1. HyDEQueryTransform：先生成假设文档再检索
  2. DecomposeQueryTransform：把复杂问题拆解为子问题
  3. 对比普通查询 vs 转换后查询

场景：DataIQ 复杂/模糊问题的检索增强。
运行：python 03_query_transform.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.query_engine.transform_query_engine import TransformQueryEngine
from llama_index.core.indices.query.query_transform import (
    HyDEQueryTransform,
    DecomposeQueryTransform,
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
            ("p1", "入职流程", "新员工入职需要签订劳动合同、领取工牌，并在 HR 系统录入银行信息。"),
            ("p2", "薪资发放", "DataIQ 每月 10 日发放上月薪资，工资单可在 OA 系统自助查询。"),
            ("p3", "办公用品申请", "办公用品在 OA 系统提交申请，行政每周五统一发放。"),
        ]
    ]


class QueryTransformDemo:
    """查询转换演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())
        self.base_engine = self.index.as_query_engine(similarity_top_k=2, response_mode="compact")

    def run(self) -> None:
        question = "我入职后要怎么领工牌和查工资？"
        print(f"查询：{question}\n")

        print("----- 1) 普通查询 -----")
        print("回答：", self.base_engine.query(question).response, "\n")

        print("----- 2) HyDEQueryTransform（先造假设文档再检索）-----")
        try:
            hyde = HyDEQueryTransform(llm=Settings.llm, include_original=True)
            hyde_engine = TransformQueryEngine(self.base_engine, query_transform=hyde)
            print("回答：", hyde_engine.query(question).response, "\n")
        except Exception as e:
            print(f"[skip] HyDE 需要可用 LLM 与嵌入模型，当前降级环境无法执行：{e}\n")

        print("----- 3) DecomposeQueryTransform（拆解为子问题）-----")
        try:
            decompose = DecomposeQueryTransform(llm=Settings.llm, verbose=False)
            decomp_engine = TransformQueryEngine(self.base_engine, query_transform=decompose)
            print("回答：", decomp_engine.query(question).response, "\n")
        except Exception as e:
            print(f"[skip] Decompose 需要可用 LLM，当前降级环境无法执行：{e}\n")

        print("""
小结：
  - HyDE：先让 LLM「假装已有答案」生成一版假设文档，用它做检索，提高命中；
  - Decompose：将「A 和 B」这类复合问题拆成子问题分别检索回答；
  - TransformQueryEngine 包裹基础引擎即可无缝增强。""",)


if __name__ == "__main__":
    QueryTransformDemo().run()