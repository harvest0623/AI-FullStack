# -*- coding: utf-8 -*-
"""
文件用途：Day08 - 04 自定义合成器
演示继承 BaseSynthesizer 自定义合成逻辑：
  1. 继承 BaseSynthesizer，实现 get_response / aget_response
  2. 自定义逻辑：逐节点拼接 + 在回答末尾附加结构化来源清单
  3. 接入 RetrieverQueryEngine 演示

场景：DataIQ 扩展合成能力（结构化溯源输出）。
运行：python 04_custom_synthesizer.py
依赖：llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.prompts import PromptTemplate
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers.base import BaseSynthesizer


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
            ("p1", "年假制度", "DataIQ 员工每年享有 15 天带薪年假。"),
            ("p2", "远程办公", "员工每周最多可在家办公三天。"),
        ]
    ]


class SourceAwareSynthesizer(BaseSynthesizer):
    """自定义合成器：在回答末尾附加「来源清单」。

    通过继承 BaseSynthesizer 并实现 get_response / aget_response，
    在调用 LLM 合 成回答之后，把各来源节点标题结构化成清单追加到响应中。
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        # 会话模板：只做一句话总结（示例自定义逻辑）
        self._qa_tmpl = PromptTemplate(
            "基于上下文用一句话回答：{context_str}。问题：{query_str}"
        )

    def _get_prompt_template(self, prompt_type=None):
        return self._qa_tmpl

    def _get_prompts(self) -> dict:
        return {"text_qa_template": self._qa_tmpl}

    def _update_prompts(self, prompts: dict) -> dict:
        if "text_qa_template" in prompts:
            self._qa_tmpl = prompts["text_qa_template"]
        return self._get_prompts()

    def _build_prompt(self, query_str, nodes):
        context = "\n".join(n.node.get_content() for n in nodes)
        return self._qa_tmpl.format(context_str=context, query_str=query_str)

    def _source_manifest(self, nodes) -> str:
        """生成结构化来源清单。"""
        lines = [f"- {n.node.metadata.get('title', 'N/A')} (score={n.score:.2f})"
                 for n in nodes]
        return "来源清单：\n" + "\n".join(lines)

    def get_response(self, query_str, nodes, **kwargs):
        # 1) 调用 LLM 合成主体回答
        response_obj = self._llm.complete(self._build_prompt(query_str, nodes))
        text = str(response_obj)
        # 2) 附加结构化来源清单
        manifest = self._source_manifest(nodes)
        return f"{text}\n\n{manifest}"

    async def aget_response(self, query_str, nodes, **kwargs):
        # 异步版本（依赖 async LLM 时使用），此处复用同步逻辑
        response_obj = await self._llm.acomplete(self._build_prompt(query_str, nodes))
        text = str(response_obj)
        return f"{text}\n\n{self._source_manifest(nodes)}"


class CustomSynthesizerDemo:
    """自定义合成器演示类。"""

    def __init__(self) -> None:
        self.has_key = setup_settings()
        self.index = VectorStoreIndex.from_documents(build_docs())

    def run(self) -> None:
        retriever = self.index.as_retriever(similarity_top_k=2)
        synth = SourceAwareSynthesizer(llm=Settings.llm)
        engine = RetrieverQueryEngine(retriever=retriever, response_synthesizer=synth)

        resp = engine.query("每年能休几天年假？")
        print("自定义合成器输出：")
        print(resp.response)
        print("\n说明：回答末尾自动附带了结构化的来源清单（来源可回溯）。")


if __name__ == "__main__":
    CustomSynthesizerDemo().run()