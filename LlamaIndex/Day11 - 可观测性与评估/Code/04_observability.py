# -*- coding: utf-8 -*-
"""
04_observability.py - 可观测性配置与追踪说明

用途：演示 LlamaIndex 的两种可观测性接入方式，并展示如何自行采集关键事件日志：
    A) 一键接入外部追踪后端（OpenTelemetry 标准 / Arize Phoenix / Langfuse / LlamaCloud）
    B) 用内置 CallbackManager 监听 RETRIEVE / LLM 等事件，离线查看检索节点与 token

由于 Phoenix / Langfuse 等为可选重依赖，本文件在不安装它们时也能运行
（A 部分仅打印配置说明；B 部分用标准回调打印事件，无额外依赖）。

运行：python 04_observability.py  （需 OPENAI_API_KEY；B 部分会真实调用一次查询）
"""
import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, VectorStoreIndex, set_global_handler
from llama_index.core.schema import Document
from llama_index.core.callbacks import CallbackManager, CBEventType, EventPayload
from llama_index.core.node_parser import SentenceSplitter
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding


# ---------- A) 外部追踪接入（示意） ----------
def configure_external_tracing(backend: str = "arize_phoenix") -> None:
    """一键接入外部追踪后端（需对应安装+运行后端服务）。"""
    print(f"[A] 将全局追踪处理器设为: {backend}")
    print("    set_global_handler(backend)")
    print("    支持的 backend：arize_phoenix / openinference / langfuse（cloud 等）")
    # 实际启用（二选一，视你安装并启动了哪个后端）：
    # set_global_handler("arize_phoenix")         # 本地 Phoenix
    # set_global_handler("extra.langfuse")        # Langfuse（含 env 配置）
    # 说明：此处为演示默认不真正启用，避免缺少后端服务导致报错。


# ---------- B) 自行采集事件日志（无额外依赖） ----------
def print_payload_describution(event_type, payload):  # noqa
    """把事件负载打印为可读描述。"""
    if event_type == CBEventType.RETRIEVE:
        nodes = payload.get(EventPayload.NODES, [])
        print(f"     命中 {len(nodes)} 个检索节点:")
        for nw in nodes[:3]:
            n = nw.node
            score = getattr(nw, "score", None)
            print(f"       - node_id={n.node_id[:8]} score={round(score,3) if score else 'n/a'}"
                  f" text={n.text[:30]}...")
    elif event_type == CBEventType.LLM:
        tokens = payload.get(EventPayload.NUM_INPUT_TOKENS)
        out_t = payload.get(EventPayload.NUM_OUTPUT_TOKENS)
        if tokens is not None or out_t is not None:
            print(f"     LLM 输入 token={tokens}, 输出 token={out_t}")


class ObservabilityDemo:
    """可观测性演示：事件回调采集 + 说明外部追踪接入。"""

    def build_index(self) -> VectorStoreIndex:
        docs = [
            Document(
                text=(
                    "DataIQ 数据治理：所有入库文档需经过 PII 脱敏；检索元数据仅暴露"
                    "权限允许的文件名与摘要，避免泄露敏感信息。"
                ),
                metadata={"file_name": "governance.md"},
            ),
        ]
        nodes = SentenceSplitter(chunk_size=256, chunk_overlap=20).get_nodes_from_documents(docs)
        return VectorStoreIndex(nodes=nodes)

    def demo_callback(self) -> None:
        """自定义回调：实时查看检索节点与 token 用量（无外部依赖）。"""
        # 收集事件
        collected: list[tuple[str, ...]] = []

        def handler(event_type, payload, **kwargs):
            collected.append((event_type, payload))

        callback_mgr = CallbackManager([handler])
        Settings.callback_manager = callback_mgr

        index = self.build_index()
        qe = index.as_query_engine()
        resp = qe.query("DataIQ 如何做数据治理？")
        print(f"\n[助手] {resp.response[:80]}")

        print("\n[B] 采集到的事件（检索 / LLM）：")
        seen = 0
        for etype, payload in collected:
            if etype in (CBEventType.RETRIEVE, CBEventType.LLM):
                print_distribution = None if etype == CBEventType.LLM else etype
                if etype == CBEventType.RETRIEVE:
                    print(f"  [{etype.value}]")
                print_payload_describution(etype, payload)
                seen += 1

    def run(self) -> None:
        # 配置 OpenAI
        Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.0)
        Settings.embed_model = OpenAIEmbedding(
            model="text-embedding-3-small", embed_batch_size=10
        )
        # A) 说明如何一键接入外部追踪
        configure_external_tracing("arize_phoenix")
        # B) 用回调在线观测
        self.demo_callback()


if __name__ == "__main__":
    ObservabilityDemo().run()