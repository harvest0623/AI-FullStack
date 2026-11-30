# -*- coding: utf-8 -*-
"""
02_custom_eval.py - 自定义评估器

用途：演示如何继承 BaseEvaluator 定义"业务指标"评估器，既不依赖 LLM、
又是确定性的（例如：答案必须包含指定关键词），并展示如何把它整合进评估流程。

核心 API：
    - from llama_index.core.evaluation import BaseEvaluator, EvaluationResult
    - 实现 async def _aevaluate_response(self, query, response, reference=None, **kwargs)
    - 直接调用 evaluator.evaluate_response(...)（同步会转 async）

运行：python 02_custom_eval.py
"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings
from llama_index.core.evaluation import BaseEvaluator, EvaluationResult
from llama_index.core.base.response.schema import Response
from llama_index.llms.openai import OpenAI

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.0)


class PaymentKwEvaluator(BaseEvaluator):
    """业务指标：判断回答是否提到至少一种支付方式。确定性规则，无需 LLM。"""

    MAYBE = ("支付宝", "微信", "对公转账", "云闪付", "银行转账")

    async def _aevaluate_response(
        self,
        query: str,
        response: Response | str,
        reference: str | None = None,
        **kwargs,
    ) -> EvaluationResult:
        text = response.response if isinstance(response, Response) else str(response)
        hit = [kw for kw in self.MAYBE if kw in text]
        passing = len(hit) > 0
        feedback = (
            f"命中支付方式：{hit}" if passing
            else "回答未提及任何列出的支付方式（支付宝/微信/对公转账等）。"
        )
        return EvaluationResult(
            query=query,
            response=str(text),
            passing=passing,
            feedback=feedback,
            score=1.0 if passing else 0.0,
        )


class CustomEvaluatorDemo:
    """自定义评估器演示。"""

    def run(self) -> None:
        evaluator = PaymentKwEvaluator()

        print("========== 自定义业务评估器：是否包含支付方式 ==========")
        ok = evaluator.evaluate_response(
            query="支持哪些支付方式？",
            response=Response(response="我们支持支付宝和微信支付。"),
        )
        print(f"[包含] passing={ok.passing} score={ok.score} feedback={ok.feedback}")

        bad = evaluator.evaluate_response(
            query="支持哪些支付方式？",
            response=Response(response="我们支持货到付款，需要当面结算。"),
        )
        print(f"[缺失] passing={bad.passing} score={bad.score} feedback={bad.feedback}")

        print("\n说明：该评估器逻辑确定、可离线回归；可进一步放入 BatchEvalRunner 批跑。")


if __name__ == "__main__":
    CustomEvaluatorDemo().run()