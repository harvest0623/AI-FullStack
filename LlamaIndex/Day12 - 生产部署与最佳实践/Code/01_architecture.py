# -*- coding: utf-8 -*-
"""
01_architecture.py - 生产架构实现

用途：构建 DataIQ 的完整生产架构骨架，展示清晰的分层：
    - config 加载（yaml + 环境变量）
    - Settings 全局配置（llm / embed_model / node_parser）
    - 索引构建服务（IndexService）
    - 查询/聊天服务（QueryService / ChatService）
    - 分层清晰、职责单一、便于单独替换与测试

需在 .env 配置 OPENAI_API_KEY。运行：python 01_architecture.py
"""
import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding


CONFIG_SAMPLE = """\
# DataIQ 业务配置示例（也可本文件动态生成后加载）
model:
  llm: gpt-4o-mini
  temperature: 0.1
  embed: text-embedding-3-small
parse:
  chunk_size: 512
  chunk_overlap: 64
retrieval:
  top_k: 3
"""


def load_config(path: str = "config.yaml") -> dict:
    """加载 yaml 业务配置（不存在则写入一份示例）。"""
    cfg_file = Path(path)
    if not cfg_file.exists():
        cfg_file.write_text(CONFIG_SAMPLE, encoding="utf-8")
    return yaml.safe_load(cfg_file.read_text(encoding="utf-8"))


# ---------- 数据层 ----------
class DataService:
    """负责文档加载与解析（数据层职责）。"""

    def build_documents(self) -> list[Document]:
        # 生产用 SimpleDirectoryReader 加载真实文件（Day03）
        return [
            Document(
                text="DataIQ 退款政策：7 天内无理由退款，大额订单需财务二次复核。",
                metadata={"file_name": "refund.md"},
            ),
            Document(
                text="DataIQ 支付方式：支付宝、微信支付、对公转账、云闪付。",
                metadata={"file_name": "payment.md"},
            ),
        ]


# ---------- 索引层 ----------
class IndexService:
    """负责构建与检索索引（索引层职责）。"""

    def build_index(self, docs: list[Document]) -> VectorStoreIndex:
        parser = Settings.node_parser
        nodes = parser.get_nodes_from_documents(docs)
        return VectorStoreIndex(nodes=nodes)


# ---------- 服务层 ----------
class QueryService:
    """查询服务（服务层职责）。"""

    def __init__(self, index: VectorStoreIndex, top_k: int = 3):
        self._engine = index.as_query_engine(similarity_top_k=top_k)

    def answer(self, question: str) -> str:
        return str(self._engine.query(question))


class ChatService:
    """聊天服务（服务层职责）。"""

    def __init__(self, index: VectorStoreIndex):
        self._engine = index.as_chat_engine(chat_mode="context")

    def chat(self, message: str) -> str:
        return str(self._engine.chat(message).response)


# ---------- 聚合入口 ----------
class ProductionArchitecture:
    """把各层组装成一个可运行的小型生产架构。"""

    def __init__(self) -> None:
        cfg = load_config()           # 1) 加载配置
        self._setup_settings(cfg)     # 2) 配置 Settings
        data_svc = DataService()      # 3) 数据层
        index_svc = IndexService()    # 4) 索引层
        self.index = index_svc.build_index(data_svc.build_documents())

    def _setup_settings(self, cfg: dict) -> None:
        model = cfg["model"]
        Settings.llm = OpenAI(model=model["llm"], temperature=model["temperature"])
        Settings.embed_model = OpenAIEmbedding(model=model["embed"], embed_batch_size=10)
        p = cfg["parse"]
        Settings.node_parser = SentenceSplitter(
            chunk_size=p["chunk_size"], chunk_overlap=p["chunk_overlap"]
        )

    def run(self) -> None:
        top_k = load_config()["retrieval"]["top_k"]
        q = QueryService(self.index, top_k=top_k)
        c = ChatService(self.index)
        print(">>> /query 示例：", q.answer("DataIQ 支持哪些支付方式？"))
        print(">>> /chat 示例：", c.chat("退款政策是几天？"))


if __name__ == "__main__":
    ProductionArchitecture().run()