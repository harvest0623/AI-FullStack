# -*- coding: utf-8 -*-
"""
04_custom_events.py - 自定义事件编排

用途：演示如何定义携带数据的自定义 Event 子类，并用它们编排一个"检索 + 回答"
的多步骤综合工作流（模拟 DataIQ 从查询到答案的完整路径）。用 Pydantic 字段
自动携带数据，事件类型驱动每一步路由。

核心 API：
    - class MyEvent(Event): field: type   # 自定义事件
    - @step 方法参数/返回类型即路由
    - ctx 保存跨步骤状态

运行：python 04_custom_events.py
"""
import asyncio

from llama_index.core.workflow import (
    Context, Event, StartEvent, StopEvent, Workflow, step,
)


class QueryEvent(Event):
    """把用户查询标准化后的事件。"""
    query: str


class RetrieveEvent(Event):
    """携带检索节点与原始查询。"""
    query: str
    nodes: list[str]


class ScoreEvent(Event):
    """携带打分后的候选答案。"""
    score: float
    answer: str


def fake_retrieval(query: str) -> list[str]:
    """模拟从索引检索相关节点。"""
    return [
        f"[节点A] 关于: {query} -> 政策原文节选 A",
        f"[节点B] 关于: {query} -> 政策原文节选 B",
    ]


class RAGWorkflow(Workflow):
    """DataIQ 检索+回答综合工作流（自定义多事件编排）。"""

    @step
    async def normalize(self, ev: StartEvent) -> QueryEvent:
        q = (ev.question or "").strip().lower()
        print(f"[normalize] 标准化查询: {q}")
        return QueryEvent(query=q)

    @step
    async def retrieve(self, ev: QueryEvent) -> RetrieveEvent:
        nodes = fake_retrieval(ev.query)
        print(f"[retrieve] 命中 {len(nodes)} 个节点")
        return RetrieveEvent(query=ev.query, nodes=nodes)

    @step
    async def synthesize(self, ctx: Context, ev: RetrieveEvent) -> ScoreEvent:
        # 简单打分作为示例（真实场景交给 LLM 合成，Day07/08 详述）
        score = min(0.95, 0.5 + 0.1 * len(ev.nodes))
        answer = f"根据资料，关于「{ev.query}」的政策结论：{ev.nodes[0]}"
        ctx.data["retrieved"] = ev.nodes  # 写入共享上下文备用
        print(f"[synthesize] 生成回答，置信度 {score:.2f}")
        return ScoreEvent(score=score, answer=answer)

    @step
    async def present(self, ev: ScoreEvent) -> StopEvent:
        note = "高置信" if ev.score > 0.8 else "需要人工复核"
        return StopEvent(result={"answer": ev.answer, "confidence": ev.score, "note": note})


async def main():
    wf = RAGWorkflow()
    result = await wf.run(question="退款政策支持哪些支付方式？")
    print(f"\n>>> 最终回答:")
    print(f"    答案: {result['answer']}")
    print(f"    置信度: {result['confidence']}")
    print(f"    备注: {result['note']}")
    print(">>> 事件编排: StartEvent -> QueryEvent -> RetrieveEvent -> ScoreEvent -> StopEvent")


if __name__ == "__main__":
    asyncio.run(main())