# -*- coding: utf-8 -*-
"""
文件用途：Day07 - 04 查询管道 Query Pipeline
演示 QueryPipeline 的多阶段编排：
  1. 定义处理模块（检索、Prompt、LLM）
  2. 链接模块（检索 → Prompt → LLM）
  3. p.run(query) 执行整个管道
  4. 若 QueryPipeline API 复杂，提供核心用法说明与降级示例

场景：DataIQ 中显式编排「检索 + 合成」的查询流程。
运行：python 04_query_pipeline.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.prompts import PromptTemplate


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


class QueryPipelineDemo:
    """查询管道演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())

    def run(self) -> None:
        from llama_index.core.query_pipeline import QueryPipeline, InputComponent

        print("===== QueryPipeline 编排：Input → Retriever → Prompt → LLM =====\n")

        # 步骤 A：检索
        retriever = self.index.as_retriever(similarity_top_k=2)

        # 步骤 B：自定义 QA Prompt（接收 query 与 context 两个输入键）
        prompt_tmpl = PromptTemplate(
            "基于以下上下文回答用户问题。\n上下文：\n{context_str}\n\n问题：{query_str}"
        )

        # —— 若 QueryPipeline API 在你的版本中较复杂，可采用下方"降级组合"方式 ——
        # 直接用 RetrieverQueryEngine 组合（最为稳妥）：
        from llama_index.core.query_engine import RetrieverQueryEngine
        from llama_index.core import get_response_synthesizer

        combined = RetrieverQueryEngine(
            retriever=retriever,
            response_synthesizer=get_response_synthesizer(response_mode="compact"),
        )
        resp = combined.query("年假有多少天？")
        print(f"[降级组合 RetrieverQueryEngine] 回答：{resp.response}")

        # —— 标准 QueryPipeline 用法（核心三要素：add_modules / add_link / run）——
        try:
            pipe = QueryPipeline(verbose=False)
            # 1) 注册模块
            pipe.add_modules({
                "input": InputComponent(),
                "retriever": retriever,
                "llm": Settings.llm,
                "prompt": prompt_tmpl,
            })
            # 2) 链接：input.query → retriever；此处简化为独立链，context 在 run 时以参数注入
            pipe.add_link("input", "prompt")
            pipe.add_link("retriever", "prompt")
            pipe.add_link("prompt", "llm")
            # 3) 执行（手动传入 query_str 与 context_str）
            nodes = retriever.retrieve("远程办公有什么要求？")
            ctx = "\n".join(n.node.text for n in nodes)
            out = pipe.run(query_str="远程办公有什么要求？", context_str=ctx)
            print(f"[QueryPipeline] llm 输出：{out}")
        except Exception as e:
            print(f"[skip] 该版本 QueryPipeline 链路构造报错：{e}")
            print("      说明：QueryPipeline 核心 = add_modules + add_link + run；"
                  "模块间用 Link 传递键值，推荐查阅对应版本官方示例。")

        print("""
小结：
  - as_query_engine() 适合简单问答；
  - QueryPipeline 适合"检索→改写→过滤→多层合成"等显式多阶段编排；
  - 若 API 复杂，可先用 RetrieverQueryEngine 组合实现同等能力，再平滑迁移到 Pipeline。""")


if __name__ == "__main__":
    QueryPipelineDemo().run()