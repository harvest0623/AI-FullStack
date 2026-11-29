# Day07 代码 - 查询引擎指南

> 运行本章代码前，请先安装依赖：
> ```
> pip install llama-index llama-index-embeddings-openai
> pip install llama-index-llms-openai python-dotenv
> ```
> 注：`llama-index` 主体已包含 core；`llama-index-llms-openai` 用于在线 LLM。

## 各文件说明

| 文件 | 说明 | 关键 API |
|------|------|---------|
| `01_query_engine.py` | 查询基础 + 来源溯源 | `index.as_query_engine()` / `query()` / `source_nodes` |
| `02_streaming_query.py` | 流式输出（打字机） | `as_query_engine(streaming=True)` / `response_gen` |
| `03_query_transform.py` | HyDE / Decompose 查询转换 | `TransformQueryEngine` / `HyDEQueryTransform` |
| `04_query_pipeline.py` | QueryPipeline 编排 + RetrieverQueryEngine 降级 | `QueryPipeline` / `RetrieverQueryEngine` |

## 无 Key 降级说明

未检测到 `OPENAI_API_KEY` 时，脚本使用 `MockLLM`（回答为占位文本）+ 内置 `HashEmbedding`，保证**结构可运行**：
- `01`：可查看 Response 结构与 source_nodes 溯源；
- `02`：MockLLM 无法流式，改为打印检索到的上下文片段；
- `03`：HyDE/Decompose 需要真实 LLM，降级环境会提示 [skip]；
- `04`：QueryPipeline 链路可能因版本/降级报错，会回退到 `RetrieverQueryEngine` 组合展示等效能力。

配置真实 Key（`.env` 中 `OPENAI_API_KEY=sk-...`）后可完整体验本章所有能力。

---

## QueryEngine 完整教程

```python
query_engine = index.as_query_engine(
    similarity_top_k=3,          # 检索条数
    response_mode="compact",     # 合成模式（Day08）
    text_qa_template=my_prompt,  # 自定义 QA Prompt
    node_postprocessors=[...],   # 后处理（Day08）
    streaming=False,
)
response = query_engine.query("问题")
```

## Response 对象使用

- `response.response`：回答文本；
- `response.source_nodes`：`List[NodeWithScore]`，实现**可溯源**（回答附证据）；
- `response.metadata`：附加信息。

## 查询参数调优

- `similarity_top_k`：越大答案信息越足但更费 token 更易串内容；
- `response_mode`：平衡质量与成本的关键（refine 最稳、compact 常用）；
- 自定义 `text_qa_template`：可约束回答语气、格式、多语言。

## 查询转换应用

| 转换 | 代码 | 适用 |
|------|------|------|
| HyDE | `HyDEQueryTransform(llm=   Settings.llm, include_original=True)` | 模糊/抽象问题 |
| Decompose | `DecomposeQueryTransform(llm=Settings.llm)` | 含「和/且」的复合问题 |

用 `TransformQueryEngine(base_engine, query_transform=...)` 包裹即可无缝增强。

## QueryPipeline 编排

核心三要素：
```python
pipe = QueryPipeline(verbose=True)
pipe.add_modules({...})          # 注册模块（检索/LLM/Prompt/输入）
pipe.add_link("a", "b", src_key=..., dest_key=...)   # 定义依赖/数据流
out = pipe.run(query="...")      # 执行
```
适用显式多阶段；简单场景用 `as_query_engine()` 即可。

## 结构化输出

配合 Pydantic `BaseModel` 定义输出 Schema，让 LLM 回答可直接 `model_validate`。适合需要程序化消费输出的场景（抽取/分类）。

## 与 ChatEngine 区别

- **QueryEngine**：单轮、无记忆，语义检索 / 一次一问一答；
- **ChatEngine**（Day09）：多轮、有对话记忆，偏对话式交互。

> **版本提示**：`llama_index.core.query_engine` 为查询引擎核心；`llama-index-llms-openai` 提供 `OpenAI` LLM（新版本不再由 core 自动携带）。若导入路径因版本变化，以官方文档为准。