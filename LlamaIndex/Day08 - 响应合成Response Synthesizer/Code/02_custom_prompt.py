# -*- coding: utf-8 -*-
"""
文件用途：Day08 - 02 定制 Prompt
演示自定义 text_qa_template 问答 Prompt：
  1. 定义定制 QA Prompt（设定角色与格式要求）
  2. 对比默认 vs 定制后的回答差异

场景：DataIQ 提问风格定制（正式、分段、带来源）。
运行：python 02_custom_prompt.py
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
            ("p1", "年假制度", "DataIQ 员工每年享有 15 天带薪年假，需提前三天在 HR 系统申请。"),
            ("p2", "出差报销", "差旅住宿每日上限 500 元，报销需在 5 个工作日内提交。"),
        ]
    ]


# 定制 QA Prompt：设定角色、约束来源、规定三段式输出结构
CUSTOM_QA = PromptTemplate(
    "你是一位严谨的企业制度顾问 DataIQ 咨询师。\n"
    "请仅依据下方提供的上下文回答，严禁编造；若信息不足请明确说明。\n"
    "请严格按照「结论 - 要点 - 参考来源」三段式组织回答。\n"
    "上下文：\n{context_str}\n\n问题：{query_str}\n回答："
)


class CustomPromptDemo:
    """定制 Prompt 对比演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())
        self.default_engine = self.index.as_query_engine(
            similarity_top_k=2, response_mode="compact")
        self.custom_engine = self.index.as_query_engine(
            similarity_top_k=2, response_mode="compact",
            text_qa_template=CUSTOM_QA,
        )

    def ask(self, engine, label: str, q: str) -> None:
        resp = engine.query(q)
        print(f"----- {label} -----")
        print(resp.response, "\n")

    def run(self) -> None:
        q = "员工每年可以休多少天年假？"
        print("对比同一问题：默认 Prompt vs 定制 Prompt\n")
        self.ask(self.default_engine, "默认 Prompt", q)
        if self.has_key:
            self.ask(self.custom_engine, "定制 Prompt", q)
        else:
            print("（MockLLM 不支持真实生成，以上为结构演示；配置 API Key 后可见明显风格差异）")


if __name__ == "__main__":
    CustomPromptDemo().run()