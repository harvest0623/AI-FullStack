# Day10 - Workflows 工作流编排 · 代码指南

本目录包含 Day10 的 4 份示例代码，围绕 DataIQ 场景演示 LlamaIndex Workflows 编排原语。

## 运行前置

```bash
pip install llama-index python-dotenv
```

> 本章示例**不调用 LLM / Embedding**，可在无 API Key 情况下直接运行，专注于 Workflows 编排本身。

## 文件清单

| 文件 | 场景 | 核心 API |
|------|------|---------|
| `01_workflow_basics.py` | 文档加载→解析→索引三步工作流 | `Workflow`、`@step`、`StartEvent`、`StopEvent`、`run()` |
| `02_wf_condition_loop.py` | 审核按风险等级分支 + 重试循环 | 多事件返回分流、循环终止条件 |
| `03_wf_parallel.py` | 并发处理多篇文档 | `@step(num_outputs=N)`、事件 fan-out、`Context` |
| `04_custom_events.py` | 检索+回答综合工作流 | 自定义 `Event` 子类携带数据 |

## 快速运行

```bash
python 01_workflow_basics.py
python 02_wf_condition_loop.py
python 03_wf_parallel.py
python 04_custom_events.py
```

## 版本要求

- Python 3.10+
- LlamaIndex 0.6+ / 0.7+（`@step` 为类内方法装饰器，`run()` 为 async）

## 学习方法

1. 先跑 `01_workflow_basics.py`，理解事件从 `StartEvent` 到 `StopEvent` 的流转。
2. `02_wf_condition_loop.py` 掌握两种最常用的控制结构（分支与循环）。
3. `03_wf_parallel.py` 关注并发 fan-out 与 `Context` 共享状态。
4. `04_custom_events.py` 学会用自定义 `Event` 编排真实 RAG 流程。

> 理论详解、对比表与实战练习见上级目录 `README.md`。Agent 完整实现为后续独立板块。