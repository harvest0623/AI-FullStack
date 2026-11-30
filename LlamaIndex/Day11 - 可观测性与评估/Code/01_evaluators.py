# -*- coding: utf-8 -*-
"""
01_evaluators.py - 内置评估器

用途：演示 LlamaIndex 内置评估器的用法：忠实性、相关性、正确性。
对示例 query + response 调用 evaluate_response，打印 passing / feedback / score。

核心 API：
    - from llama_index.core.evaluation import FaithfulnessEvaluator, RelevancyEvaluator, CorrectnessEvaluator
    - evaluator.evaluate_response(query=..., response=...) -> EvaluationResult
    - result.passing / result.feedback / result.score

注意：伪样本不走真实索引，直接构造 Response 演示评估器语义。
需在 .env 配置 OPENAI_API_KEY。

运行：python 01_evaluators.py
"""
import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings
from llama_index.core.llms import ChatResponse
from llama_index.core.base.response.schema import Response
from llama_index.core.schema import NodeWithScore, TextNode
from llama_index.core.evaluation import (
    FaithfulnessEvaluator,
    RelevancyEvaluator,
    CorrectnessEvaluator,
)
from llama_index.llms.openai import OpenAI

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.0)


def make_response(text: str, contexts: list[str]) -> Response:
    """构造带 source_nodes 的 Response 供评估。"""
    nodes = [
        NodeWithScore(node=TextNode(text=c), score=0.9) for c in contexts
    ]
    return Response(response=text, source_nodes=nodes)


class EvaluatorDemo:
    """内置评估器演示。"""

    def run(self) -> None:
        faith = FaithfulnessEvaluator()
        relev = RelevancyEvaluator()
        correct = CorrectnessEvaluator()

        # 源上下文
        contexts = [
            "退款政策：7 天内可无理由退款。",
            "支持支付方式包括：支付宝、微信、对公转账。",
        ]

        print("========== 1) Faithfulness 忠实性 ==========")
        # 忠实（答案源于上下文）
        r_faithful = make_response("7 天内可无理由退款。", contexts)
        res = faith.evaluate_response(query="退款政策是？", response=r_faithful)
        print(f"忠实样例  passing={res.passing}  score={res.score}")
        print(f"           feedback={res.feedback}")
        # 不忠实（编造上下文没有的内容）
        r_hall = make_response("可无理由退款且赠送双倍积分。", contexts)
        res2 = faith.evaluate_response(query="退款政策是？", response=r_hall)
        print(f"幻觉样例  passing={res2.passing}")
        print(f"           feedback={res2.feedback}")

        print("\n========== 2) Relevancy 相关性 ==========")
        # 切题
        r_ok = make_response("统一支持支付宝和微信支付。", contexts)
        res3 = relev.evaluate_response(query="支持哪些支付方式？", response=r_ok)
        print(f"切题样例  passing={res3.passing}  feedback={res3.feedback}")
        # 离题
        r_off = make_response("今天的天气很好。", contexts)
        res4 = relev.evaluate_response(query="支持哪些支付方式？", response=r_off)
        print(f"离题样例  passing={res4.passing}  feedback={res4.feedback}")

        print("\n========== 3) Correctness 正确性（需参考答案） ==========")
        r_ref = make_response("7 天内可无理由退款。", contexts)
        res5 = correct.evaluate_response(
            query="退款政策是？",
            response=r_ref,
            reference="7 天内可无理由退款，运费自担。",
        )
        print(f"参考答案  passing={res5.passing}  score={res5.score}")
        print(f"           feedback={res5.feedback}")


if __name__ == "__main__":
    EvaluatorDemo().run()