# -*- coding: utf-8 -*-
"""
01_workflow_basics.py - 第一个工作流

用途：演示 Workflows 的最小用法，构建 DataIQ "文档加载 → 解析 → 索引"三步工作流。
事件从这里(StartEvent)流到那里(StopEvent)，每个步骤都用 @step 装饰器定义，
通过函数签名（参数/返回类型）驱动事件路由。

核心 API：
    - from llama_index.core.workflow import Workflow, Event, StartEvent, StopEvent, step
    - await workflow.run(**kwargs) 触发；StopEvent.result 为返回值

运行：python 01_workflow_basics.py
"""
import asyncio

from llama_index.core.schema import Document, TextNode
from llama_index.core.workflow import (
    Event, StartEvent, StopEvent, Workflow, step,
)


# 1) 定义中间事件：携带已加载的原始文档
class LoadedEvent(Event):
    docs: list[Document]


# 2) 定义中间事件：携带已解析的节点
class ParsedEvent(Event):
    nodes: list[TextNode]


class DataPipelineWorkflow(Workflow):
    """DataIQ 加载 -> 解析 -> 索引 三步工作流。"""

    @step
    async def load(self, ev: StartEvent) -> LoadedEvent:
        print(f"[load] 收到输入路径: {ev.path}")
        # 模拟从文件加载 Document（真实场景用 Loader，见 Day03）
        docs = [
            Document(text=f"{ev.path} 的第 {i} 段内容") for i in range(1, 4)
        ]
        print(f"[load] 加载了 {len(docs)} 个 Document")
        return LoadedEvent(docs=docs)

    @step
    async def parse(self, ev: LoadedEvent) -> ParsedEvent:
        print("[parse] 开始把 Document 切成 Node")
        nodes = []
        for i, d in enumerate(ev.docs):
            # 简单模拟切分：每篇文档文本切为 2 个节点
            split = "，".join(t for t in d.text)
            nodes.append(TextNode(text=f"{d.text} [chunk1]"))
            nodes.append(TextNode(text=f"{d.text} [chunk2]"))
        print(f"[parse] 生成 {len(nodes)} 个 Node")
        return ParsedEvent(nodes=nodes)

    @step
    async def index(self, ev: ParsedEvent) -> StopEvent:
        print(f"[index] 为 {len(ev.nodes)} 个节点构建索引")
        # 真实场景：VectorStoreIndex(nodes=ev.nodes)，Day05 详述
        index_name = f"数据索引@{len(ev.nodes)}节点"
        return StopEvent(result=index_name)


async def main():
    wf = DataPipelineWorkflow()
    # run() 生成 StartEvent(path=...) 并驱动整条链路
    result = await wf.run(path="docs/intro.txt")
    print(f"\n>>> 工作流返回：{result}")
    print(">>> 事件流转：StartEvent -> LoadedEvent -> ParsedEvent -> StopEvent")


if __name__ == "__main__":
    asyncio.run(main())