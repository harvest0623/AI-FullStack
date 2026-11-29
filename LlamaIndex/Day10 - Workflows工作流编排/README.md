# Day10 - Workflows 工作流编排

> 用"事件 + 步骤"构建可组合、可控制、可观测的 LlamaIndex 数据工作流。

到 Day09 为止，我们的 DataIQ 主要依赖 LlamaIndex 内置的 QueryEngine / ChatEngine 完成"检索 + 合成"。但真实系统往往需要**自己控制流程**：先加载一批文档、逐条解析、按条件分流、失败重试、甚至并行处理多路任务。要支撑这些，你需要一套通用的编排原语——这正是一个层面上的 **Workflows**。

本章是 LlamaIndex 的**事件驱动编排原语**专项。我们只关注 Workflows 本身如何工作（Event / Step / Context、条件分支、循环、并发、错误处理），不深入 Agent 的完整实现——那是后续独立板块的内容。

---

## 目录

- [本章简介](#本章简介)
- [学习目标](#学习目标)
- [理论知识](#理论知识)
- [代码文件说明](#代码文件说明)
- [关键知识点总结](#关键知识点总结)
- [实战练习](#实战练习)

---

## 本章简介

**Workflows（工作流）是 LlamaIndex 提供的、以"事件（Event）与步骤（Step）"为基石的事件驱动编排框架。** 你可以把它理解为：把一段复杂的处理逻辑拆成一个个带输入/输出事件的函数（Step），让数据像流水线一样从 `StartEvent` 流到 `StopEvent`，期间可随意做条件分流、循环、并行。

它在能力上**取代/增强了早期 QueryPipeline 的编排能力**：

- QueryPipeline 偏数据流、偏索引查询，适合"固定的几个连续步骤"。
- Workflows 是通用的、基于事件的编排，适合多步骤数据处理、条件分支、循环，甚至是 **Agent 的基础**。

一个 Workflow 最小形态：

```python
from llama_index.core.workflow import (
    Workflow, Event, StartEvent, StopEvent, step,
)

class MyWorkflow(Workflow):
    @step
    async def ingest(self, ev: StartEvent) -> StopEvent:
        print("收到输入：", ev.input)
        return StopEvent(result=f"处理完成: {ev.input}")

async def main():
    wf = MyWorkflow()
    result = await wf.run(input="DataIQ 文档")
    print(result)   # "处理完成: DataIQ 文档"
```

---

## 学习目标

完成本章后，你应能够：

- 理解 Workflows 的核心概念：Event / Step / Context / StartEvent / StopEvent
- 使用 `@step` 装饰器定义步骤，用类型注解驱动事件分派
- 让事件在步骤间流转，最终由 `run()` 触发并取回 `StopEvent`
- 利用"返回不同事件类型"实现条件分支，用"重新触发上游事件 + 终止条件"实现循环
- 利用事件 fan-out 实现多个步骤的并发执行
- 对比 Workflows 与 QueryPipeline / LangGraph，在合适场景做选择
- 掌握步骤异常处理与降级策略，理解 Workflows 是 Agent 的基础

---

## 理论知识

### Workflows 概念

- **定义**：共用 Event 与 Step 的**事件驱动**编排框架。
- **核心价值**：把"数据流水 + 业务分支"显式化，代码可读、可测、可编排。
- **典型适用**：多步骤数据处理、条件分支、循环、并行、Agent。

一个 Workflow 由三件套构成：**Event（数据载体）、Step（处理单元）、Context（共享上下文）**。

### 核心概念

| 概念 | 说明 |
|------|------|
| `Event` | 步骤间传递的对象，携带数据（自定义字段）。内置 `StartEvent`、`StopEvent` |
| `Step` | 用 `@step` 装饰器定义的函数，消费事件、产出事件 |
| `Workflow` | 承载步骤的编排容器，`workflow.run()` 触发执行 |
| `Context` | 步骤间共享的存储（`ctx`），用于保存中间状态 |

定义步骤的两种方式：

```python
from llama_index.core.workflow import step

# 方式一：在 Workflow 子类内部用 @step 装饰方法（推荐）
class WF(Workflow):
    @step
    async def a(self, ev: StartEvent) -> StopEvent:
        return StopEvent(result=ev.input)

# 方式二：实例化后 add_step 注入（动态装配）
wf = Workflow()
```

### 定义 Step

- 用 `@step` 装饰器标记方法即为步骤。
- **函数签名即路由**：参数的类型注解决定了该 Step 消费什么事件（如接收 `StartEvent`），返回值类型决定产出的事件。
- 同类型事件可被多个 Step 消费（fan-out 并发）；一个 Step 可用 `@step(num_outputs=N)` 声明多个输出。
- 步骤通常是 `async`（Workflows 以 asyncio 驱动）。

```python
class DocWorkflow(Workflow):
    @step
    async def load(self, ev: StartEvent) -> Event:
        docs = load_files(ev.path)   # 读取文档
        return ParsedEvent(nodes=parse(docs))

    @step
    async def index(self, ev: ParsedEvent) -> StopEvent:
        idx = build_index(ev.nodes)
        return StopEvent(result=idx)
```

### 事件流转

`workflow.run(**kwargs)` 时：

1. 把 kwargs 包装为 `StartEvent`。
2. 交给所有接收 `StartEvent` 的 Step。
3. 每个 Step 消费事件，产出一个或多个新 `Event`。
4. 新事件继续被下游对应类型的 Step 消费……直到某个 Step 返回 `StopEvent`。
5. `run()` 返回 `StopEvent` 携带的 `result`。

事件通过**自定义字段**传递数据，例如 `StartEvent(input="...")` 后用 `ev.input` 读取。

### 条件分支与循环

**条件分支**——Step 返回不同类型的事件来触发不同后续步骤：

```python
class AuditWorkflow(Workflow):
    @step
    async def gate(self, ev: StartEvent) -> RiskHighEvent | RiskLowEvent:
        if ev.amount > 10_000:
            return RiskHighEvent(order=ev.order)
        return RiskLowEvent(order=ev.order)

    @step
    async def high(self, ev: RiskHighEvent) -> StopEvent:
        return StopEvent(result=f"高风险，需人工复核：{ev.order}")

    @step
    async def low(self, ev: RiskLowEvent) -> StopEvent:
        return StopEvent(result=f"低风险，自动通过：{ev.order}")
```

**循环**——Step 重新触发上游事件，直到满足终止条件：

```python
class LoopWorkflow(Workflow):
    @step
    async def loop(self, ev: StartEvent) -> StartEvent | StopEvent:
        count = (ctx.count if hasattr(self, "ctx") else 0) + 1
        ...
        if count < 5:
            return StartEvent(...)   # 重新进入循环
        return StopEvent(result=count)
```

> 循环务必带终止条件（如最大次数），避免死循环。也可借助 `Context` 保存计数。

### 并发步骤

当多个 Step 都接收**同一类型**的事件时，Workflows 会把该事件 fan-out 给它们**并行**执行；或一个 Step 产出 N 个事件被同一下游并行消费。可用 `@step(num_outputs=N)` 声明一个步骤扇出多个输出以提升吞吐。

```python
class ParallelWorkflow(Workflow):
    @step
    async def process_many(self, ev: StartEvent) -> list[ProcessEvent]:
        # 一次性返回多个同类事件，触发下游多个并行实例
        return [ProcessEvent(file=f) for f in ev.files]
```

### Workflows vs QueryPipeline

| 维度 | QueryPipeline | Workflows |
|------|--------------|-----------|
| 偏重 | 数据流、索引查询 | 通用事件编排 |
| 节点 | 输入输出用名字连接 | 事件类型驱动自动路由 |
| 分支/循环 | 受限 | 天然支持 |
| 并发 | 有限 | fan-out 原生支持 |
| 适用 | 简单固定管线 | 复杂/循环/Agent |

**选择原则**：简单固定的查询管线用 QueryPipeline；需要条件、循环、并行或多轮编排时用 Workflows。

### 与 LangGraph 对比

| 维度 | LangGraph | LlamaIndex Workflows |
|------|-----------|----------------------|
| 范式 | Graph 状态图（state + node + edge） | 事件驱动编排 |
| 状态 | 显式 `State`（TypedDict） | `Context` / 事件字段 |
| 数据流 | 显式边的连接与状态写入 | 事件类型自动分派 |
| 分支 | `Conditional Edge` | 步骤返回不同事件类型 |

两者都能图式编排；LangGraph 强调状态与显式边，Workflows 更轻、更事件化。在纯 LlamaIndex 生态内使用 Workflows 最顺手。

### 中断与错误处理

- 单个步骤抛异常会中断执行；可在 `run()` 外层捕获。
- 在步骤内用 `try/except` 实现**降级**：失败时返回兜底事件而非让整个流程崩溃。

```python
@step
async def risky(self, ev: StartEvent) -> StopEvent:
    try:
        data = call_api(ev.query)
        return StopEvent(result=data)
    except Exception as e:
        return StopEvent(result=f"降级：使用缓存结果（{e}）")
```

### Agent 前缀

Workflows 是实现 Agent 的基础——例如 ReAct（推理 + 行动 + 观察）循环，天然可以建模为"选择工具 → 执行工具 → 内部反馈 → 决定下一步"的事件驱动循环。**完整 Agent 实现将在后续独立板块深入**，本章只掌握 Workflows 本身。

---

## 代码文件说明

| 文件 | 说明 | 核心 API |
|------|------|---------|
| `01_workflow_basics.py` | 第一个工作流：文档加载→解析→索引三步 | `Workflow`、`@step`、`StartEvent`、`StopEvent`、`run()` |
| `02_wf_condition_loop.py` | 条件分支与循环：按风险等级分流 + 循环重试（带最大次数） | 多事件分支、循环终止 |
| `03_wf_parallel.py` | 并发步骤：事件 fan-out 并行处理多文档 | `@step(num_outputs=N)`、并行收集 |
| `04_custom_events.py` | 自定义事件编排：检索+回答综合工作流 | 自定义 `Event` 子类携带数据 |

---

## 关键知识点总结

### 核心概念速查

| 概念 | 说明 |
|------|------|
| `Event` | 数据载体，字段即数据 |
| `Step` | `@step` 函数，参数类型决定路由 |
| `StartEvent` | 工作流入口 |
| `StopEvent` | 工作流出口，`run()` 返回其 `result` |
| `Context` | 跨步骤共享状态 |
| `run()` | 触发执行 |

### 定义 Step 语法

```python
@step
async def name(self, ev: XxxEvent) -> YyyEvent:
    return YyyEvent(...)
```

### 三种编排框架对比

| 框架 | 范式 | 状态 | 适用 |
|------|------|------|------|
| QueryPipeline | 数据流管线 | 参数字典 | 固定简单管线 |
| Workflows | 事件驱动 | Context/事件字段 | 条件/循环/并行/Agent |
| LangGraph | 状态图 | 显式 State | 复杂图与状态编排 |

### 事件流转流程

```
run(kwargs) -> StartEvent -> StepA(消费) -> EventB
                                       -> StepB(消费) -> EventC -> ... -> StopEvent(result) -> run()返回
```

---

## 实战练习

1. **数据清洗工作流**：用 `01_workflow_basics.py` 的思路，构建"读取 CSV → 清洗空值 → 去重 → 输出统计"的四步工作流，每步产出独立事件。
2. **带阈值的重试循环**：在 `02_wf_condition_loop.py` 基础上实现"调用外部接口失败则重试，最多 3 次"的循环，超出后返回降级结果。
3. **并行转译**：基于 `03_wf_parallel.py`，把 3 篇英文文档并行翻译为中文并汇总——体会事件 fan-out 对吞吐的提升，统计总耗时。