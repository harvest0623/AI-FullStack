# Day09 - 聊天引擎 Chat Engine · 代码指南

本目录包含 Day09 的 4 份示例代码，围绕 DataIQ 多轮知识问答演示 `ChatEngine` 的四种核心能力。

## 运行前置

```bash
pip install llama-index llama-index-embeddings-openai python-dotenv
# .env 中配置
#   OPENAI_API_KEY=sk-xxxxxxxx
```

> 示例默认使用 OpenAI；如需本地模型，可把 `Settings.llm` / `Settings.embed_model` 换成 Ollama 等（需对应安装 `llama-index-llms-ollama` 等）。

## 文件清单

| 文件 | 场景 | 核心 API |
|------|------|---------|
| `01_context_chat.py` | DataIQ 多轮知识问答，每轮检索 + 记忆 | `index.as_chat_engine(chat_mode="context")`、`chat()`、`response.source_nodes` |
| `02_condense_chat.py` | 追问场景：展示"那……呢"被压缩成完整查询，并与 context 对比 | `chat_mode="condense_question"` |
| `03_chat_memory.py` | 对话记忆管理：token_limit、reset、自定义历史、持久化 | `ChatMemoryBuffer`、`chat_history`、`reset()` |
| `04_stream_chat.py` | 流式聊天：打字机效果 + 异步 | `stream_chat()`、`achat()`、`astream_chat()` |

## 快速运行

```bash
python 01_context_chat.py
python 02_condense_chat.py
python 03_chat_memory.py
python 04_stream_chat.py
```

## 依赖版本要求

- Python 3.10+
- LlamaIndex 0.6+ / 0.7+
- `ChatMemoryBuffer.from_defaults(token_limit=..., chat_history=...)`
- `index.as_chat_engine(chat_mode=...)`

## 学习方法

1. 先跑 `01_context_chat.py`，理解"每轮检索 + 记忆 + 引用来源"。
2. 运行 `02_condense_chat.py`，重点观察追问如何被压缩、与 context 的差异。
3. `03_chat_memory.py` 展示了记忆管理的核心细节，是生产多用户会话设计的基石。
4. `04_stream_chat.py` 演示产品级交互体验所需的流式与异步能力。

> 更多理论讲解与实战练习，见上级目录 `README.md`。