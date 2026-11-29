# -*- coding: utf-8 -*-
"""
文件用途：Day08 - 03 后处理器 Postprocessor
演示用 node_postprocessors 净化检索结果：
  1. SimilarityPostprocessor 相似度阈值过滤
  2. KeywordNodePostprocessor 关键词过滤
  3. metadata 过滤（自定义）
  4. 对比过滤前后的检索节点

场景：DataIQ 检索结果去噪。
运行：python 03_postprocessor.py
依赖：llama-index llama-index-embeddings-openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.postprocessor import (
    SimilarityPostprocessor,
    KeywordNodePostprocessor,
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


def load_embed_model():
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        from llama_index.embeddings.openai import OpenAIEmbedding
        return OpenAIEmbedding(model="text-embedding-3-small", api_key=api_key)
    print("[embed] 未检测到 API Key，降级使用 HashEmbedding（仅演示）\n")
    return HashEmbedding()


def build_docs() -> list[Document]:
    return [
        Document(text=text, metadata={"doc_id": did, "title": title, "category": cat})
        for did, title, cat, text in [
            ("p1", "年假制度", "HR", "DataIQ 员工每年享有 15 天带薪年假。"),
            ("p2", "远程办公", "HR", "员工每周最多可在家办公三天。"),
            ("p3", "出差报销", "财务", "差旅住宿每日上限 500 元。"),
            ("p4", "面试流程", "招聘", "技术岗位面试分两轮：技术面与 HR 面。"),
        ]
    ]


class PostprocessorDemo:
    """后处理器演示类。"""

    def __init__(self) -> None:
        Settings.embed_model = load_embed_model()
        self.index = VectorStoreIndex.from_documents(build_docs())

    def retrieve_all(self, q: str):
        return self.index.as_retriever(similarity_top_k=5).retrieve(q)

    def show(self, nodes):
        for nws in nodes:
            print(f"  - {nws.node.metadata['category']}/{nws.node.metadata['title']} "
                  f"(score={nws.score:.4f})")

    def run(self) -> None:
        q = "年假怎么休？"
        print(f"查询：{q}\n")

        raw = self.retrieve_all(q)
        print(f"[原始检索] {len(raw)} 条：")
        self.show(raw)

        # 1) 相似度阈值过滤
        post = SimilarityPostprocessor(similarity_cutoff=0.45)
        filtered = post.postprocess_nodes(raw, query_str=q)
        print(f"\n[SimilarityPostprocessor, cutoff=0.45] → {len(filtered)} 条：")
        self.show(filtered)

        # 2) 关键词过滤（要求包含「年」）
        kw = KeywordNodePostprocessor(required_keywords=["年"])
        filtered_kw = kw.postprocess_nodes(raw, query_str=q)
        print(f"\n[KeywordNodePostprocessor, 必含关键词=年] → {len(filtered_kw)} 条：")
        self.show(filtered_kw)

        # 3) 自定义 metadata 过滤（只保留 HR 分类）
        def keep_hr(nws):
            return nws.node.metadata.get("category") == "HR"
        custom = [n for n in raw if keep_hr(n)]
        print(f"\n[自定义 metadata 过滤, category=HR] → {len(custom)} 条：")
        self.show(custom)

        print("""
小结：后处理器在「合成前」净化检索结果——去掉低相似度、不含关键词或
不属于指定分类的节点，让 Synthesizer 只基于高质量上下文作答。""")


if __name__ == "__main__":
    PostprocessorDemo().run()