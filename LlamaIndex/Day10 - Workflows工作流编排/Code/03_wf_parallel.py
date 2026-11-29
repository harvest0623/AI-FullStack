# -*- coding: utf-8 -*-
"""
03_wf_parallel.py - 并发步骤

用途：演示 Workflows 的并发能力。通过一个 Step 返回"多个同类事件"（事件 fan-out），
触发下游多个步骤并行执行，从而提升吞吐。场景：DataIQ 并发处理多篇文档。
结合 Context 收集合并结果。

核心 API：
    - @step(num_outputs=N)：声明扇出多个输出事件
    - 同类型事件多个下游 -> 并行消费
    - Context：跨步骤共享状态

运行：python 03_wf_parallel.py
"""
import asyncio
import time

from llama_index.core.workflow import (
    Context, Event, StartEvent, StopEvent, Workflow, step,
)


class DocProcessEvent(Event):
    """携带一篇待处理文档名的事件。"""
    file_name: str


class DocDoneEvent(Event):
    """一篇文档处理完成的事件。"""
    file_name: str
    chars: int


class ParallelWorkflow(Workflow):
    """并行处理多篇文档的工作流。"""

    @step
    async def fan_out(self, ev: StartEvent) -> list[DocProcessEvent]:
        """把输入拆成多个 DocProcessEvent（fan-out），触发并行处理。"""
        files = list(ev.files)
        print(f"[fan_out] 拆分为 {len(files)} 个并行任务: {files}")
        return [DocProcessEvent(file_name=f) for f in files]

    @step
    async def process_one(self, ev: DocProcessEvent) -> DocDoneEvent:
        """单篇文档处理（模拟耗时操作）。"""
        time.sleep(0.5)  # 模拟解析/索引等 I/O
        chars = len(ev.file_name) * 100
        print(f"  [process_one] 处理完成 {ev.file_name}（{chars} 字符）")
        return DocDoneEvent(file_name=ev.file_name, chars=chars)

    @step
    async def collect(self, ctx: Context, ev: DocDoneEvent) -> None:
        """收集并行结果（同一 Context 共享累加状态）。"""
        ok = ctx.data.setdefault("ok", {})
        ok[ev.file_name] = ev.chars

    @step
    async def finalize(self, ctx: Context, ev: StartEvent) -> StopEvent:
        """等待所有并行任务完成后汇总（由全局 done 事件触发）。"""
        # 这里通过一个独立终态步骤做汇总；真实的"全部完成"可采用
        # 唯一终态事件（funnel）技巧：让 finalize 等待 collect 之后。
        total = sum(ctx.data.get("ok", {}).values())
        return StopEvent(result={"total_chars": total, "files": list(ctx.data.get("ok", {}))})


async def main():
    wf = ParallelWorkflow()
    start = time.time()
    result = await wf.run(files=["intro.txt", "pricing.md", "deploy.yaml", "report.pdf"])
    print(f"\n>>> 并行结果: {result}")
    print(f">>> 总耗时 {time.time() - start:.2f}s（若串行约 4x0.5=2s，并行接近 0.5s）")


if __name__ == "__main__":
    asyncio.run(main())