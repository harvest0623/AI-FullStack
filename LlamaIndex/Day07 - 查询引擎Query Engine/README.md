# Day07 - 查询引擎 Query Engine

> 一次查询，得到回答与来源。Query Engine 是 LlamaIndex 面向用户的问题问答入口。

Day06 的 Retriever 只负责「查资料」，返回一堆节点。但用户真正想要的是一句**回答**。把「检索到的上下文」变成「自然语言回答」的组装工作，就落在 **Query Engine（查询引擎）** 身上。

---

## 本章简介

**Query Engine（查询引擎）** 是 LlamaIndex 的**问答接口**：给它一个问题，它在内部完成「检索 → 后处理 → 合成」，一次性返回**回答文本**与**来源节点**。

它是 Day06 Retriever 与后续 Day08 Response Synthesizer 的组合体：

```
QueryEngine = Retriever（检索，Day06）
            + NodePostprocessor（后处理，Day08）
            + ResponseSynthesizer（合成，Day08）
```

创建方式极简，从索引直接拿：

```python
query_engine = index.as_query_engine()
response = query_engine.query("问题")
print(response.response)            # 回答文本
for sn in response.source_nodes:    # 来源节点（可溯源）
    print(sn.node.metadata)
```

除了 `as_query_engine()` 这一站式入口，LlamaIndex 还允许**自定义组合 Retriever + Synthesizer**，并通过**查询转换（Query Transform）**与**查询管道（Query Pipeline）**处理复杂查询。本章以 **DataIQ 企业知识库** 为场景，逐一演示。

---

## 学习目标

完成本章后，你应该能够：

1. 理解 Query Engine 的概念与组成（Retriever + Synthesizer + Postprocessor）。
2. 用 `index.as_query_engine()` 创建查询引擎，并掌握 `query()` 与返回的 `Response` 对象。
3. 读懂 `Response`（`response` / `source_nodes` / `metadata`），实现回答溯源。
4. 配置常用查询参数（`similarity_top_k` / `text_qa_template` / `response_mode` / `node_postprocessors`）。
5. 实现**流式查询**（逐块输出，打字机效果），了解异步 `aquery`。
6. 掌握**查询转换**（HyDE / Decompose）对复杂查询的增强。
7. 了解 **Query Pipeline** 的多阶段编排思想。
8. 区分 Query Engine 与后续 Chat Engine（单轮 vs 多轮记忆）。

---

## 理论知识

### 一、Query Engine 概念

Query Engine 是**对索引进行查询并返回响应**的组件。它把「检索 + 合成」封装成一个对外方法 `query()`，用户不必关心内部如何取上下文、如何生成回答。

| 组成 | 职责 | 对应章节 |
|------|------|---------|
| Retriever | 从索引检索相关 Node | Day06 |
| ResponseSynthesizer | 将 Node 合成回答 | Day08 |
| NodePostprocessor | 对检索结果后处理过滤 | Day08 |

### 二、创建方式

```python
# 方式一：最简，从索引拿
query_engine = index.as_query_engine()

# 方式二：自定义组合（精细控制每一步）
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core import get_response_synthesizer

query_engine = RetrieverQueryEngine(
    retriever=index.as_retriever(similarity_top_k=3),
    response_synthesizer=get_response_synthesizer(response_mode="refine"),
    node_postprocessors=[SimilarityPostprocessor(similarity_cutoff=0.3)],
)
```

> 新版本中 `RetrieverQueryEngine` 是最常用的 QueryEngine；`index.as_query_engine()` 内部返回的就是它（或其变体）。

### 三、query() 方法与 Response 对象

```python
response = query_engine.query("DataIQ 年假有几天？")
```

返回的 `Response` 对象属性：

| 属性 | 类型 | 说明 |
|------|------|------|
| `response` | `str` | 回答文本 |
| `source_nodes` | `List[NodeWithScore]` | 被引用的来源节点（校正答案依据） |
| `metadata` | `dict` | 附加信息（如索引类型、检索参数） |

**来源溯源**是 Query Engine 的核心价值之一——回答可与证据对应：

```python
print(response.response)
for sn in response.source_nodes:
    print(f"- {sn.node.metadata.get('title')} ({sn.score:.2f})")
```

### 四、查询参数配置

在 `as_query_engine()` 中可直接传参：

| 参数 | 作用 | 对应 |
|------|------|------|
| `similarity_top_k` | 检索条数（透传给 retriever） | 检索 |
| `text_qa_template` | 自定义 QA Prompt | 合成（Day08） |
| `response_mode` | 响应合成模式（refine/compact…） | 合成（Day08） |
| `node_postprocessors` | 检索后处理 | 后处理（Day08） |

```python
query_engine = index.as_query_engine(
    similarity_top_k=3,
    response_mode="compact",
    text_qa_template=my_prompt,
)
```

### 五、流式查询

对大模型逐块输出可实现打字机效果：

```python
query_engine = index.as_query_engine(streaming=True)
response = query_engine.query("讲讲年假制度")
for chunk in response.response_gen:   # 生成器逐块产出
    print(chunk, end="", flush=True)
print()
```

异步版本使用 `await query_engine.aquery(...)`（新版本区分 `aquery` / `aquery_stream`）。

### 六、查询转换 Query Transform

当用户问题表述复杂或模糊时，可先对查询**改写/拆解**再检索：

| 转换器 | 行为 | 适用 |
|--------|------|------|
| `HyDEQueryTransform` | 先生成假设回答文档，再用它检索 | 提升检索命中率 |
| `DecomposeQueryTransform` | 把复杂问题拆成若干子问题分别回答 | 多步骤/复合问题 |

用 `TransformQueryEngine` 包裹基础引擎：

```python
from llama_index.core.query_engine.transform_query_engine import TransformQueryEngine
from llama_index.core.indices.query.query_transform import HyDEQueryTransform

hyde = HyDEQueryTransform(llm=Settings.llm, include_original=True)
query_engine = TransformQueryEngine(base_engine, query_transform=hyde)
```

> **版本提示**：早期版本用 `ServiceContext` 注入 llm；新版本 `HyDEQueryTransform(llm=...)` 直接接收 LLM 实例。

### 七、Query Pipeline

`QueryPipeline` 把查询拆成多个步骤（模块），再线性/分支链接，比单个 QueryEngine 更灵活：

```python
from llama_index.core.query_pipeline import QueryPipeline, InputComponent

p = QueryPipeline(verbose=True)
p.add_modules({
    "input": InputComponent(),
    "retriever": retriever_o,          # 检索
    "llm": Settings.llm,               # 合成
    "prompt": prompt_tmpl,
})
p.add_link("input", "retriever")
p.add_link("retriever", "prompt")
p.add_link("prompt", "llm")
output = p.run(query="问题")
```

> 适用：需要「改写查询 → 检索 → 过滤 → 多种合成」等显式编排的复杂场景。简单问答用 `as_query_engine()` 即可。

### 八、结构化输出

可用 Pydantic 结构化输出，让 LLM 的回答符合指定 Schema（如返回 JSON/Pydantic 模型），便于程序消费。

### 九、与其他引擎

| 引擎 | 记忆 | 轮次 | 适用 |
|------|------|------|------|
| **QueryEngine** | 无 | 单轮 | 一次一问一答、语义检索 |
| **ChatEngine**（Day09） | 有 | 多轮 | 带上下文的连续对话 |

> Query Engine 每问独立、无记忆；Chat Engine 维护对话历史。二者可通过 Common 检索复用索引。

---

## 代码文件说明

| 文件 | 内容 | 场景 |
|------|------|------|
| `01_query_engine.py` | 查询基础 + 来源溯源 | DataIQ 基础知识问答 |
| `02_streaming_query.py` | 流式输出（打字机） | 流式响应 |
| `03_query_transform.py` | HyDE / Decompose 查询转换对比 | 复杂查询增强 |
| `04_query_pipeline.py` | QueryPipeline 多阶段编排 | 显式 pipeline |
| `README.md` | 查询引擎指南 | 参考文档 |

> 运行顺序：`01 → 02 → 03 → 04`。

---

## 关键知识点总结

### QueryEngine 组成

```
QueryEngine = Retriever + ResponseSynthesizer + NodePostprocessor
```

### 创建方式对比表

| 方式 | 特点 |
|------|------|
| `index.as_query_engine()` | 最简，默认走索引 |
| `RetrieverQueryEngine(retriever=, response_synthesizer=, node_postprocessors=)` | 精细控制每一步 |
| Query Pipeline | 多阶段显式编排 |

### Response 对象速查

- `.response`：回答文本；
- `.source_nodes`：`List[NodeWithScore]` 来源节点，可溯源；
- `.metadata`：附加信息。

### 查询参数

`similarity_top_k` / `text_qa_template` / `response_mode` / `node_postprocessors` / `streaming`。

### 查询转换类型

- `HyDEQueryTransform`：先造假设回答再检索；
- `DecomposeQueryTransform`：拆子问题分别答。

### QueryPipeline 概念

步骤（module）+ 链接（link）+ `p.run()`，可显式编排 检索→重写→合成。

---

## 实战练习

1. **DataIQ 问答 + 溯源**：构建索引 → `as_query_engine()` → 问 3 个问题，每次打印回答并列出每条回答的 `source_nodes`（标题 + 分数），观察回答是否与来源一致。
2. **流式查询**：用 `streaming=True` 实现打字机效果，与普通 `query()` 对比；再体验 `await query_engine.aquery(...)`（在 async 函数中）。
3. **查询转换对比**：对一个复合/模糊问题，分别用普通引擎、`HyDEQueryTransform`、`DecomposeQueryTransform` 查询，比较回答质量与检索命中的差异。
4. **自定义 QueryEngine**：用 Day06 的自定义 `DepartmentRetriever` + `get_response_synthesizer(response_mode="compact")` 组装 `RetrieverQueryEngine`，实现「只答财务部问题」的知识库问答。

> **检查点**：能否说出 `Response.source_nodes` 的用途？能否区分 QueryEngine（无记忆）与 ChatEngine（有记忆）？