# Day11 - 可观测性与评估 · 代码指南

本目录包含 Day11 的 4 份示例代码，围绕 DataIQ 演示"评估 + 可观测"闭环。

## 运行前置

```bash
pip install llama-index llama-index-embeddings-openai python-dotenv
# .env 中配置 OPENAI_API_KEY（评估器基于 LLM）
# 可选追踪后端：arize-phoenix / langfuse 等（04 可离线运行）
```

## 文件清单

| 文件 | 场景 | 核心 API |
|------|------|---------|
| `01_evaluators.py` | 忠实性/相关性/正确性三合一演示 | `FaithfulnessEvaluator`、`RelevancyEvaluator`、`CorrectnessEvaluator`、`evaluate_response()` |
| `02_custom_eval.py` | 自定义业务规则评估器（无需 LLM） | 继承 `BaseEvaluator` |
| `03_dataset_eval.py` | 带标注数据集批量评估 + 报告汇总 | `LabelledRagDataset`、`BatchEvalRunner`、`aevaluate_queries` |
| `04_observability.py` | 可观测性接入与事件回调采集 | `CallbackManager`、`CBEventType`、`EventPayload`、`set_global_handler` |

## 快速运行

```bash
python 01_evaluators.py
python 02_custom_eval.py
python 03_dataset_eval.py
python 04_observability.py
```

## 版本要求

- Python 3.10+
- LlamaIndex 0.6+ / 0.7+
- 评估结果是 `EvaluationResult`（`passing` / `feedback` / `score`）

## 学习方法

1. 先跑 `01_evaluators.py`，理解忠实性/相关性/正确性对同一素材的不同判断。
2. `02_custom_eval.py` 学会用确定性规则评估业务指标。
3. `03_dataset_eval.py` 掌握系统化批量评估与报告生成，是回归测试基础。
4. `04_observability.py` 两用：可一键接外部追踪，也可离线用回调看检索与 token。

> 理论详解、指标对比表与生产评估策略见上级目录 `README.md`。