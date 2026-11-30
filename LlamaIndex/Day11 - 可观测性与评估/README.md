# Day11 - 可观测性与评估

> 没有评估就没有优化；可观测性让你"看见"系统内部，评估让质量"可以量化"。

到 Day10，我们已经能用 LlamaIndex 构建出一套完整的知识问答/多轮对话应用。但"能跑"不等于"跑得好"。一个问题模型会多个范本、检索可能捞回无关内容、Prompt 改一个字结果就变——**如何证明我们的 DataIQ 可靠且不断变好？**

答案就是本月的两个关键词：**Observe（可观测）→ Evaluate（评估）**。可观测性让你看清每一步（检索了什么、用了多少 Token、延迟多久、命中哪些节点）；评估让质量变成可量化、可回归的指标（忠实性、相关性、正确性）。这是把原型变成产品的分水岭。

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

任何 LLM 应用在投入真实业务前都要回答三个问题：

1. **它答得对不对**？→ 用 **Evaluator（评估器）** 打分。
2. **它每次是怎么答的**？→ 用 **可观测性（Tracing/Tracking）** 还原执行路径。
3. **改动后是变好还是变差**？→ 用**回归测试 + 数据集批量评估**持续保障。

LlamaIndex 内置了多种基于 LLM 的 **Evaluator**（忠实性、相关性、正确性等），并提供 `LabelledRagDataset` 做**批量数据集评估**；在可观测性侧，可通过 OpenTelemetry / Arize Phoenix / Langfuse 等采集追踪。本章围绕 DataIQ，带你把这套"评估 + 观测"闭环搭起来。

---

## 学习目标

完成本章后，你应能够：

- 理解评估在 LlamaIndex 中的作用，建立 Observe → Evaluate 闭环
- 使用 `FaithfulnessEvaluator` / `RelevancyEvaluator` / `CorrectnessEvaluator` / `ContextRelevancyEvaluator`
- 用 `evaluate_response()` 评估失败，理解 `EvaluationResult`（passing/feedback/score）
- 用 `LabelledRagDataset` 批量评估并用 `BatchEvalRunner` 生成报告
- 区分忠实性/相关性/正确性的适用场景
- 配置 OpenTelemetry / Arize Phoenix / Langfuse 可观测性，读懂检索与合成追踪
- 通过继承自定义 Evaluator，评估业务指标

---

## 理论知识

### 评估在 LlamaIndex 中的作用

评估是"质量度量闭环"中的一环：

```
Observe（可观测）  ──>  发现行为模式 / 失败根因
Evaluate（评估）   ──>  量化质量指标 / 回归测试
优化（改 Prompt/检索/合成） ──>  再 Observe / Evaluate
```

LlamaIndex 把"用 LLM 判断 LLM 输出质量"封装成 **Evaluator**，可以无监督地自动评分。

### Evaluator 概念

`Evaluator` 是**评估模型输出的组件**，绝大多数基于 LLM：它把"评估指令 + 待评估内容"发给另一个 LLM，返回结构化结果（是否通过、评语、可选的数值评分）。

核心方法：

```python
result = evaluator.evaluate_response(
    query=query,
    response=response_obj,     # Response 或 AgentChatResponse 或纯文本
    reference=reference,       # 仅需要参考答案的评估器使用
)
# result.passing  (bool)
# result.feedback (str)
# result.score    (float|None)
```

### 内置 Evaluator（重点）

| Evaluator | 评估目标 | 一句话 | 关键参数 |
|-----------|---------|--------|---------|
| `FaithfulnessEvaluator` | 答案是否**忠实于给定上下文**（防幻觉） | 回答有没有编造来源里没有的内容 | query, response |
| `RelevancyEvaluator` | 回答是否**切题**（回答当前问题） | 答非所问则失败 | query, response |
| `CorrectnessEvaluator` | 与**参考答案**对比的准确度 | 需要 golden 答案 | query, response, reference |
| `ContextRelevancyEvaluator` | 检索出的**上下文**是否与问题相关 | 检索质量（小上下文） | query, contexts |

> 对 DataIQ 类 RAG，最常用的是 **Faithfulness（防止幻觉）** 与 **Relevancy（切题）**。

### 评估流程

单个评估的最小闭环：

```python
from llama_index.core.evaluation import FaithfulnessEvaluator

evaluator = FaithfulnessEvaluator()
response = query_engine.query("退款政策是什么？")
result = evaluator.evaluate_response(query="退款政策是什么？", response=response)

print(result.passing)    # True/False
print(result.feedback)   # 理由
print(result.score)      # 通常 None 或以数值给分（取决于构造）
```

`EvaluationResult` 是统一的评估结果对象（早先叫 `EvaluatorResult`），字段稳定。

### 数据集评估

单条评估不够；要衡量系统整体质量，用**带标注的数据集**做批量评估：

- `LabelledRagDataset`：由若干 `LabelledRagDataExample(query, reference_answer, reference_contexts)` 组成。
- `BatchEvalRunner`：并行跑多个 Evaluator，输出结构化结果。

```python
from llama_index.core.evaluation import LabelledRagDataset, LabelledRagDataExample
from llama_index.core.evaluation import BatchEvalRunner

dataset = LabelledRagDataset(example=examples)
runner = BatchEvalRunner(
    evaluators={"faithfulness": FaithfulnessEvaluator(),
                 "relevancy": RelevancyEvaluator()},
    show_progress=True,
)
# async：在 asyncio 环境中运行
import asyncio
results = asyncio.run(runner.aevaluate_queries(...))
```

评估报告即一张按示例 × 评估器组织的表格，可聚合出通过率。

### 评估指标说明

| 指标 | 关注点 | 失败含义 | 适用场景 |
|------|--------|---------|---------|
| 忠实性 | 是否照搬来源、有无幻觉 | 答案包含来源没有的信息 | 知识库 RAG（必做） |
| 相关性 | 是否回答用户所问 | 答非所问 / 离题 | 通用问答 |
| 正确性 | 是否与标准答案一致 | 与 golden 不符 | 有标注的评测集 |

> **关键区别**：忠实性关心"有没有编"，相关性关心"有没有答到点上"，正确性关心"和标准答案合不合"。

### 可观测性（重点）

可观测性定位"系统内部发生了什么"。LlamaIndex 支持多种方案：

| 方案 | 类型 | 特性 |
|------|------|------|
| `LlamaTrace`（LlamaCloud） | 云端托管 | 一键接入、界面完善 |
| **OpenTelemetry / OpenInference** | 开放标准 | 中立、可对接任意后端 |
| **Arize Phoenix** | 自托管（可本地） | 可视化、无需上云 |
| **Langfuse** | 第三方平台 | 团队协作、可自托管 |

追踪内容通常包括：**token 使用、检索命中的节点、每步延迟、Prompt/响应**。

```python
# 一键接入（示例，本地跑 Arize Phoenix 时用 arize_phoenix）
from llama_index.core import set_global_handler
set_global_handler("arize_phoenix")
```

不用外部平台时，也可用内置 `CallbackManager` + 回调事件自行观测检索与合成过程（见 `04_observability.py`）。

### 配置可观测性

- 通过环境变量（如 `PHOENIX_API_KEY`）+ `set_global_handler` 配置。
- 通过 `CallbackManager` 挂接回调，监听 `CBEventType.RETRIEVE` / `LLM` / `NODE_PARSING` 等事件。
- 可观测字段：请求/响应 token 数、检索节点 id 与分数、延迟、事件时间线。

### 自定义评估

业务指标（如"答案是否包含产品名""长度是否达标"）可继承实现：

```python
from llama_index.core.evaluation import BaseEvaluator
from llama_index.core.async_utils import run_async_tasks

class MyEvaluator(BaseEvaluator):
    async def _aevaluate_response(self, query, response, reference=None, ...):
        ...
        return EvaluationResult(query=query, response=..., passing=..., feedback=...)
```

再把它放进 `BatchEvalRunner` 与内置评估器一起跑。

### 生产评估策略

- **开发期**：用构造的样例快速反馈，改 Prompt 后重跑。
- **生产期**：用直径带标注的 `LabelledRagDataset` + `BatchEvalRunner` 做**回归测试**（CI 里跑），防止改动导致质量回退。
- 先小量（几十条）跑通流程，再逐步扩大数据集；把"忠实性/相关性的通过率"作为核心 KPЧ。

---

## 代码文件说明

| 文件 | 说明 | 核心 API |
|------|------|---------|
| `01_evaluators.py` | 内置评估器：忠实性/相关性/正确性 | `FaithfulnessEvaluator`、`RelevancyEvaluator`、`CorrectnessEvaluator`、`evaluate_response()` |
| `02_custom_eval.py` | 自定义评估：业务规则/指标 | 继承 `BaseEvaluator` |
| `03_dataset_eval.py` | 数据集批量评估与报告 | `LabelledRagDataset`、`BatchEvalRunner` |
| `04_observability.py` | 可观测性配置与追踪说明 | `CallbackManager`、`CBEventType`、`set_global_handler` |

> 需 API Key 运行（评估器基于 LLM）。若仅观模/改，可只阅读 `04_observability.py` 的配置说明。

---

## 关键知识点总结

### Evaluator 对比表

| Evaluator | 问题 | 需要的输入 |
|-----------|------|-----------|
| FaithfulnessEvaluator | 答案是否忠实于上下文 | query, response |
| RelevancyEvaluator | 是否切题 | query, response |
| CorrectnessEvaluator | 与参考答案一致 | query, response, reference |
| ContextRelevancyEvaluator | 检索上下文是否相关 | query, contexts |

### 评估流程速查

```python
result = evaluator.evaluate_response(query=..., response=...)
# -> EvaluationResult(passing, feedback, score)
```

### 可观测性工具对比

| 工具 | 托管 | 可视化 | 首选场景 |
|------|------|--------|---------|
| LlamaTrace | 云 | 好 | LlamaCloud 用户 |
| OpenTelemetry | 自建/任后端 | 中 | 中立标准 |
| Arize Phoenix | 自托管 | 好 | 本地/隐私 |
| Langfuse | 第三方 | 好 | 团队协作 |

### 评估 vs 可观测性

- **可观测性**回答"发生了什么"（检索了谁、多久、多少 token）。
- **评估**回答"做得好不好"（是否忠实/切题/正确）。
- 二者组成 **Observe → Evaluate → Optimize** 闭环。

---

## 实战练习

1. **幻觉检测**：构造一个"答案编造了来源之外信息"的样例，分别跑 Faithfulness 与 Relevancy，观察哪个 `passing=False`，体会二者评估目标差异。
2. **批量回归**：基于 `03_dataset_eval.py`，为自己知识库造 5 条带参考答案的 `LabelledRagExample`，跑 `BatchEvalRunner`，打印忠实性/相关性通过率。
3. **自定义指标**：用 `02_custom_eval.py` 实现一个"答案必须包含至少一种支付方式名称"的自定义评估器，并接入 `BatchEvalRunner` 与内置评估器同跑。