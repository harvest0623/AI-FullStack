# Day08 代码 - 响应合成指南

> 运行本章代码前，请先安装依赖：
> ```
> pip install llama-index llama-index-embeddings-openai llama-index-llms-openai python-dotenv
> ```
> 注：`llama-index-llms-openai` 用于在线 LLM；`llama-index` 已含 core。

## 各文件说明

| 文件 | 说明 | 关键 API |
|------|------|---------|
| `01_response_modes.py` | 同一批节点多 response_mode 对比 | `get_response_synthesizer(response_mode=)` / `synthesize()` |
| `02_custom_prompt.py` | 自定义 text_qa_template | `as_query_engine(text_qa_template=)` |
| `03_postprocessor.py` | 相似度/关键词/metadata 过滤 | `SimilarityPostprocessor` / `KeywordNodePostprocessor` |
| `04_custom_synthesizer.py` | 继承 BaseSynthesizer 自定义合成 | `ResponseSynthesizer` 子类 / `RetrieverQueryEngine` |

## 无 Key 降级说明

未检测到 `OPENAI_API_KEY` 时使用 `MockLLM` + `HashEmbedding`：
- `01`：可执行、观察各 response_mode 的调用与长度；
- `02`：默认 Prompt 可见结构化；定制 Prompt 因 MockLLM 无法区别文本，需配置 Key 看真实风格差异；
- `03`：纯检索 + 过滤，无 LLM 依赖，可完全离线演示；
- `04`：自定义合成器结构完整，用 MockLLM 可运行，配置 Key 后看真实合成效果。

---

## response_mode 完整对比与选择决策表

| 模式 | 质量 | 成本 | 多 Node | 推荐场景 |
|------|------|------|---------|---------|
| `refine` | ★★★★★ | 高 | 好 | 严谨结论、逐步求证 |
| `compact` | ★★★★ | 中 | 好 | **通用默认** |
| `tree_summarize` | ★★★★ | 中高 | 很好 | 多文档综合总结 |
| `accumulate` | ★★★ | 低 | 一般 | 逐节点作答后拼接 |
| `simple_summarize` | ★★★ | 低 | 差 | 节点少求快 |
| `no_text` | —— | 无 | —— | 只要上下文证据 |

**决策**：求稳 `compact`；极致质量 `refine`；大量节点 `tree_summarize`；只要证据 `no_text`。

## 自定义 Prompt 模板

```python
from llama_index.core.prompts import PromptTemplate

QA_TEMPLATE = PromptTemplate(
    "你是一位严谨的企业制度顾问。\n"
    "仅依据上下文回答，不得编造。\n"
    "请按「结论-要点-参考来源」组织回答。\n"
    "上下文：\n{context_str}\n\n问题：{query_str}\n回答："
)
engine = index.as_query_engine(text_qa_template=QA_TEMPLATE)
```

## Postprocessor 使用

```python
from llama_index.core.postprocessor import (
    SimilarityPostprocessor,
    KeywordNodePostprocessor,
)
engine = index.as_query_engine(
    node_postprocessors=[
        SimilarityPostprocessor(similarity_cutoff=0.4),           # 按相似度
        KeywordNodePostprocessor(required_keywords=["年"]),        # 按关键词
    ]
)
# metadata 过滤：自定义遍历 nodes 抽出指定 category 即可
```

> 后处理器在「合成前」运行，去掉低质/无关节点 → 提升合成输入质量 → 提升回答质量与稳定性。

## 自定义 Synthesizer

```python
from llama_index.core.response_synthesizers.base import BaseSynthesizer

class MySynthesizer(BaseSynthesizer):
    def get_response(self, query_str, nodes, **kwargs):
        context = "\n".join(n.node.get_content() for n in nodes)
        text = str(self._llm.complete(f"基于上下文回答：{context}。问题：{query_str}"))
        return text  # 可附加结构化来源清单等

    async def aget_response(self, query_str, nodes, **kwargs):
        ...
```
接入：`RetrieverQueryEngine(retriever=..., response_synthesizer=MySynthesizer(llm=Settings.llm))`。

> 需实现基类抽象方法：`_get_prompt_template` / `_get_prompts` / `_update_prompts` / `get_response` / `aget_response`。

## 合成质量优化最佳实践

1. 选对 `response_mode`（避免简单模式硬塞大量节点被截断）；
2. 用定制 `text_qa_template` 约束格式与语气；
3. 合成前用 Postprocessor 过滤噪声；
4. 合理设置 `similarity_top_k`，控制送入合成的上下文规模；
5. 生产环境把 Prompt 模板集中管理、纳入评估（Day11）。

> **版本提示**：`get_response_synthesizer` 位于 `llama_index.core`；`BaseSynthesizer` 位于 `llama_index.core.response_synthesizers.base`。若你的版本导入路径有差异，以官方文档为准。