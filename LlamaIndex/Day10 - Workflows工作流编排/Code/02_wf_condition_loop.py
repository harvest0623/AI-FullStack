# -*- coding: utf-8 -*-
"""
02_wf_condition_loop.py - 条件分支与循环

用途：演示 Workflows 的两个关键能力：
    1) 条件分支：一个 Step 返回不同类型的事件，触发不同的后续 Step。
       场景：DataIQ 审核流程按订单金额风险等级分流（高危人工/低危自动）。
    2) 循环：Step 重新触发上游事件并带终止条件（最大次数），用于重试/迭代。

运行：python 02_wf_condition_loop.py
"""
import asyncio

from llama_index.core.workflow import (
    Event, StartEvent, StopEvent, Workflow, step,
)


# --- 风险分支相关事件 ---
class RiskHighEvent(Event):
    order_id: str
    amount: float


class RiskLowEvent(Event):
    order_id: str
    amount: float


class AuditWorkflow(Workflow):
    """审核工作流：按订单金额分支。"""

    @step
    async def gate(self, ev: StartEvent) -> RiskHighEvent | RiskLowEvent:
        print(f"[gate] 审核订单 {ev.order_id}，金额 {ev.amount} 元")
        if ev.amount > 10000:
            return RiskHighEvent(order_id=ev.order_id, amount=ev.amount)
        return RiskLowEvent(order_id=ev.order_id, amount=ev.amount)

    @step
    async def handle_high(self, ev: RiskHighEvent) -> StopEvent:
        return StopEvent(result=f"订单 {ev.order_id} 属于【高风险】，转入人工复核")

    @step
    async def handle_low(self, ev: RiskLowEvent) -> StopEvent:
        return StopEvent(result=f"订单 {ev.order_id} 属于【低风险】，自动通过")


# --- 循环(重试)相关 ---
class RetryEvent(Event):
    attempt: int


def external_call(attempt: int) -> str:
    """模拟一个"前两次失败、第三次成功"的外部接口。"""
    if attempt < 3:
        raise RuntimeError("接口超时")
    return "清洗结果 OK"


class RetryWorkflow(Workflow):
    """带最大次数终止的重试循环。"""

    @step
    async def try_call(self, ev: RetryEvent | StartEvent) -> RetryEvent | StopEvent:
        if isinstance(ev, StartEvent):
            attempt = 1
        else:
            attempt = ev.attempt + 1

        print(f"[retry] 第 {attempt} 次尝试...")
        if attempt > 4:  # 终止条件：最多尝试 4 次
            return StopEvent(result="重试次数耗尽，降级为缓存结果")

        try:
            data = external_call(attempt)
            return StopEvent(result=data)
        except RuntimeError:
            # 重新触发上游事件，进入下一轮循环
            return RetryEvent(attempt=attempt)


async def main():
    print("========== 条件分支：审核流程 ==========")
    wf = AuditWorkflow()
    print("@" , await wf.run(order_id="O-001", amount=1200.0))
    print("@" , await wf.run(order_id="O-002", amount=30000.0))

    print("\n========== 循环：重试直到成功 ==========")
    rw = RetryWorkflow()
    print(">>>", await rw.run())


if __name__ == "__main__":
    asyncio.run(main())