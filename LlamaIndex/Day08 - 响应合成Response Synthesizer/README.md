# Day08 - 响应合成 Response Synthesizer

> 检索到的节点如何变成一句高质量回答，取决于 response_mode 与 Prompt 的设计。

Day06 拿到相关节点，Day07 我们通过 Query Engine 拿到了回答。回答是如何由节点「拼」出来的？答案就在 **Response Synthesizer（响应合成器）**——它是 Query Engine 的**合成部分**，也是本章的主角。

---

## 本章简介

**Response Synthesizer（响应合成器）** 负责**把检索到的 Node 合成为最终回答**。它决定了：

- **回答质量**：是否忠实覆盖上下文、是否条理清晰；
- **成本**：同一批节点，不同合成策略消耗的 LLM token 差异巨大。

它的核心可配置项是 **`response_mode`**（合成模式）与 **`text_qa_template`**（自定义 Prompt）。

对检索结果，我们还可以先用 **Postprocessor（后处理器）** 过滤掉低质/无关片段，再送入合成器，进一步提升合成输入质量。更进一步，可以继承 `BaseSynthesizer` 编写**自定义合成器**。

本章以 **DataIQ 企业知识库** 的场景（多文档总结、提问风格定制、检索结果净化）为例，逐一演示 response_mode、自定义 Prompt、Postprocessor 与自定义 Synthesizer。

---

## 学习目标

完成本章后，你应该能够：

1. 理解 Response Synthesizer 在 Query Engine 中的定位（合成部分）。
2. 掌握各 `response_mode` 的行为、质量/成本差异，并针对场景选择。
3. 通过 `text_qa_template` 自定义问答 Prompt，控制回答风格与结构。
4. 使用 Postprocessor（`SimilarityPostprocessor` / `KeywordNodePostprocessor` / metadata 过滤）净化检索结果。
5. 继承 `BaseSynthesizer` 编写自定义合成器，结合结构化输出扩展能力。
6. 综合各技巧优化合成质量。

---

## 理论知识

### 一、Response Synthesizer 概念

Response Synthesizer 输入「查询 + 一批检索到的 Node」，输出一句经过 LLM 合成的回答：

```
查询 + List[NodeWithScore]
        │
        ▼
Response Synthesizer（LLM 合成）
        │
        ▼
回答文本
```

它是 Query Engine 的**合成部分**。你用 `index.as_query_engine()` 或 `RetrieverQueryEngine` 时，内部都挂了一个 Synthesizer。可单独获取：

```python
from llama_index.core import get_response_synthesizer
synth = get_response_synthesizer(response_mode="compact")
resp = synth.synthesize(question, nodes=nodes)
```

### 二、response_mode 详解（重点）

| 模式 | 行为 | 特点 |
|------|------|------|
| `refine` | 逐个 Node 依次精炼：每读一个 Node 就更新一次回答 | 质量最高、成本高、串行 |
| `compact` | 先把所有 Node 压缩进上下文（过长则分批），再 refine | 平衡，**最常用** |
| `tree_summarize` | 先把 Node 分组做树形摘要，逐层归并 | 适合**多 Node** 摘要 |
| `accumulate` | 每个 Node 单独回答，再拼接 | 保留全部节点信息 |
| `simple_summarize` | 简单地把全部 Node 塞给 LLM 一次总结 | 快速但超限易截断 |
| `no_text` | 只返回检索到的节点，不合成回答 | 仅需证据/语义搜索 |

> **refine 流程**：设初始空回答 → 读 Node1 精炼 → 读 Node2 在上一版基础上再精炼 → … 每步都重新调用 LLM，故质量高但 Token 消耗大。

### 三、response_mode 对比表

| 模式 | 质量 | 成本 | 多 Node | 适用 |
|------|------|------|---------|------|
| `refine` | ★★★★★ | 高 | 好 | 关键结论、需逐步求证 |
| `compact` | ★★★★ | 中 | 好 | 通用问答（推荐默认） |
| `tree_summarize` | ★★★★ | 中高 | 很好 | 多文档总结 |
| `accumulate` | ★★★ | 低 | 一般（拼接） | 需要各节点都作答 |
| `simple_summarize` | ★★★ | 低 | 差（超限截断） | 节点少、求快 |
| `no_text` | —— | 无 LLM | —— | 只要上下文 |

**选择口诀**：求稳用 `compact`；追求极致质量用 `refine`；大量节点总结用 `tree_summarize`；只要证据用 `no_text`。

### 四、text_qa_template 自定义 Prompt

默认 QA Prompt 是通用模板。定制化可控制**角色、语气、结构**：

```python
from llama_index.core.prompts import PromptTemplate
from llama_index.core import Settings

QA_TEMPLATE = PromptTemplate(
    "你是一位严谨的企业制度顾问 DataIQ。\n"
    "请仅依据下面提供的上下文回答，不得编造。\n"
    "格式要求：先给结论，再分点说明，最后标注引用来源标题。\n"
    "上下文：\n{context_str}\n\n问题：{query_str}\n回答："
)

Settings.llm.update_prompts({"text_qa_template": QA_TEMPLATE})   # 全局
# 或局部
engine = index.as_query_engine(text_qa_template=QA_TEMPLATE)
```

### 五、合成质量优化

- 选对 `response_mode`（见对比表）；
- 定制 `text_qa_template` 引导回答格式与语气；
- 用 Postprocessor 过滤低相似度/无关节点，减少噪声输入。

### 六、Postprocessor 后处理器

合成前对检索节点做净化，提升输入质量：

| 后处理器 | 作用 |
|---------|------|
| `SimilarityPostprocessor` | 按相似度阈值过滤低分节点 |
| `KeywordNodePostprocessor` | 按是否含指定关键词过滤 |
| metadata 过滤（自定义） | 只保留特定 metadata 的节点 |

```python
from llama_index.core.postprocessor import SimilarityPostprocessor

engine = index.as_query_engine(
    node_postprocessors=[SimilarityPostprocessor(similarity_cutoff=0.4)]
)
```

> `SimilarityPostprocessor` 依赖各节点带 score；`KeywordNodePostprocessor` 在 `required_keywords` / `exclude_keywords` 中配置。

### 七、自定义 Synthesizer

继承 `BaseSynthesizer`，实现受保护方法即可自定义合成逻辑：

```python
from llama_index.core.response_synthesizers.base import BaseSynthesizer

class MySynthesizer(BaseSynthesizer):
    def get_response(self, query_str, nodes, **kwargs):
        # 自定义：拼接节点 + 结构化输出
        ctx = "\n".join(n.node.text for n in nodes)
        llm_output = self._llm.complete(...)
        return llm_output.text
```

> `BaseSynthesizer` 需实现 `get_response`（同步）与 `aget_response`（异步）；构造参数含 `llm`、`prompt_helper`、`text_qa_template` 等。

### 八、与 Settings / Prompt 集成

- 依赖 `Settings.llm`（合成调用的模型）与 `Settings.embed_model`（检索）；
- Prompt 可通过 `Settings.llm.update_prompts({...})` 全局注入，也可在每次 `as_query_engine(...)` 中局部指定；
- 生产环境建议统一在配置层维护 Prompt 模板。

---

## 代码文件说明

| 文件 | 内容 | 场景 |
|------|------|------|
| `01_response_modes.py` | 同一批节点用不同 response_mode 合成并对比 | DataIQ 多文档总结 |
| `02_custom_prompt.py` | 自定义 text_qa_template，对比默认 vs 定制回答 | 回答风格定制 |
| `03_postprocessor.py` | 相似度/关键词/metadata 后处理前后对比 | 检索结果净化 |
| `04_custom_synthesizer.py` | 继承 BaseSynthesizer 自定义合成 | 扩展合成能力 |
| `README.md` | 响应合成指南 | 参考文档 |

> 运行顺序：`01 → 02 → 03 → 04`。

---

## 关键知识点总结

### response_mode 对比表（速查）

| 模式 | 质量 | 成本 | 多 Node | 推荐场景 |
|------|------|------|---------|---------|
| `refine` | 高 | 高 | 中 | 严谨结论 |
| `compact` | 高 | 中 | 好 | 通用默认 |
| `tree_summarize` | 高 | 中高 | 很好 | 多文档综述 |
| `accumulate` | 中 | 低 | 一般 | 逐节点作答 |
| `simple_summarize` | 中 | 低 | 差 | 快速 |
| `no_text` | —— | 无 | —— | 只要上下文 |

### 合成原理

```
query + nodes → (可选 Postprocessor 过滤) → response_mode 策略 → LLM → 回答
```

### Postprocessor 类型速查

- `SimilarityPostprocessor(similarity_cutoff=...)`：分数阈值过滤；
- `KeywordNodePostprocessor(required_keywords=[] / exclude_keywords=[])`：关键词过滤；
- 自定义 metadata 过滤：写一个小函数或自定义 postprocessor。

### Synthesizer 选择决策表

| 需求 | 选择 |
|------|------|
| 通用问答 | `compact`（默认推荐） |
| 回答质量优先、可接受高成本 | `refine` |
| 大量节点总结 | `tree_summarize` |
| 只要证据不做总结 | `no_text` |
| 特殊业务逻辑 | 自定义 `BaseSynthesizer` |

---

## 实战练习

1. **response_mode 对比**：固定同一批检索节点（如 DataIQ 全部政策文档），分别用 `refine` / `compact` / `tree_summarize` / `accumulate` / `simple_summarize` 合成"总结公司全部福利制度"，比较各模式的输出长度、结构与遗漏情况。
2. **定制 Prompt**：自定义一个"语气正式、按 结论-要点-来源 三段输出"的 `text_qa_template`，与默认 Prompt 回答同一问题，对比差异。
3. **后处理器**：对一次检索，应用 `SimilarityPostprocessor(similarity_cutoff=0.5)`，对比过滤前后的节点个数与后续回答质量。
4. **自定义 Synthesizer**：继承 `BaseSynthesizer` 实现一个"把所有来源标题作为结构化清单附加到回答末尾"的合成器，接入 `RetrieverQueryEngine` 验证。

> **检查点**：能否说清 6 个 response_mode 的区别与选择依据？能否解释 Postprocessor 为什么能提升合成质量？