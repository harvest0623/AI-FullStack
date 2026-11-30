# -*- coding: utf-8 -*-
"""
03_dataset_eval.py - 数据集批量评估

用途：演示用"带标注数据集"对 RAG 系统做系统化批量评估。
    - 构建 LabelledRagDataset（若干 LabelledRagDataExample）
    - 用 BatchEvalRunner 并行跑多个内置评估器
    - 从结果生成一份简单的评估报告（通过率汇总）

核心 API：
    - from llama_index.core.evaluation import LabelledRagDataset, LabelledRagDataExample, BatchEvalRunner
    - await runner.aevaluate_queries(dataset, query_engine_or_list)
    - 也可用 runner.evaluate_queries（同步包装）

需在 .env 配置 OPENAI_API_KEY。运行：python 03_dataset_eval.py
"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.evaluation import (
    LabelledRagDataset,
    LabelledRagDataExample,
    BatchEvalRunner,
    FaithfulnessEvaluator,
    RelevancyEvaluator,
)
from llama_index.core.schema import Document
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.0)
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small", embed_batch_size=10)


class DatasetEvalDemo:
    """数据集批量评估与报告演示。"""

    def build_dataset(self) -> LabelledRagDataset:
        examples = [
            LabelledRagDataExample(
                query="DataIQ 有多少天无理由退款期？",
                reference_answer="订单付款后 7 天内可无理由申请退款。",
                reference_contexts=["退款政策：7 天内可无理由退款。"],
            ),
            LabelledRagDataExample(
                query="DataIQ 支持哪些支付方式？",
                reference_answer="支付宝、微信支付、企业银行转账、云闪付。",
                reference_contexts=["支付方式包括支付宝、微信支付、企业银行转账和云闪付。"],
            ),
            LabelledRagDataExample(
                query="大额订单需要什么特殊处理？",
                reference_answer="单笔超过 1 万元的订单需要财务二次复核。",
                reference_contexts=["大额订单（单笔超过 1 万元）需要财务二次复核。"],
            ),
        ]
        return LabelledRagDataset(example=examples)

    def build_qe(self) -> VectorStoreIndex:
        docs = [
            Document(
                text=(
                    "退款政策：数据付款后 7 天内可无理由申请退款，运费由用户承担。"
                    "单笔超过 1 万元的订单需要财务二次复核。支付方式包括：支付宝、"
                    "微信支付、企业银行转账和云闪付。对公转账需 1-2 个工作日到账。"
                ),
                metadata={"file_name": "policy.md"},
            ),
            Document(
                text=(
                    "DataIQ 支持对接 PDF、Word、Markdown、CSV 等多种格式，并支持"
                    "私有化部署，推荐 16 核 CPU、64GB 内存。"
                ),
                metadata={"file_name": "intro.md"},
            ),
        ]
        return VectorStoreIndex.from_documents(docs)

    async def run(self) -> None:
        dataset = self.build_dataset()
        qe = self.build_qe().as_query_engine()

        runner = BatchEvalRunner(
            evaluators={
                "faithfulness": FaithfulnessEvaluator(),
                "relevancy": RelevancyEvaluator(),
            },
            show_progress=True,
        )
        # 对每个示例用 query_engine 生成答案后并行评估
        results = await runner.aevaluate_queries(
            dataset.as_dict()["examples"],  # sequence 形式
            qe,
        )

        # ---------- 生成简单报告 ----------
        print("\n================ 评估报告 ================")
        metric_names = list(results.keys())
        for name in metric_names:
            passing = sum(1 for r in results[name] if r.passing)
            total = len(results[name])
            print(f"  {name:>12}: {passing}/{total} 通过 （{passing/total:.0%}）")
        print("============ 每条样例详情 ============")
        for i in range(len(dataset.examples)):
            for name in metric_names:
                r = results[name][i]
                print(f"  样例{i}.{name}: passing={r.passing} | {r.feedback}")


if __name__ == "__main__":
    asyncio.run(DatasetEvalDemo().run())