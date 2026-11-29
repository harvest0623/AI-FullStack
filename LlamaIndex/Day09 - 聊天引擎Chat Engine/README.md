# Day09 - 聊天引擎 Chat Engine

> 为知识问答注入对话记忆，从"单轮应答"升级为"多轮交互式问答"。

在 Day07 我们学会了用 Query Engine 完成单轮问答——提出问题、得到回答，仅此而已。但真实的生产系统（例如企业知识库 DataIQ）需要的是**连续对话**：员工先问"退款政策是什么"，不满足再追问"那支持哪些支付方式"，或指代性提问"刚才那几条的细则呢？"。这要求系统能**记住上下文、识别指代、维持多轮交互**。

这正是 Chat Engine 的价值所在。本章将系统讲解 LlamaIndex 的 Chat Engine——一个**带对话记忆的多轮问答引擎**，并围绕 DataIQ 场景手把手实现"上下文聊天、问题压缩、对话记忆、流式聊天"四种核心能力。

---

## 目录

- [本章简介](#本章简介)
- [学习目标](#学习目标)
- [理论知识](#理论知识)
  - [Chat Engine 概念](#chat-engine-概念)
  - [ChatMemoryBuffer 对话记忆](#chatmemorybuffer-对话记忆)
  - [ChatEngine 类型](#chatengine-类型)
  - [创建 ChatEngine](#创建-chatengine)
  - [chat() 方法](#chat-方法)
  - [流式聊天](#流式聊天)
  - [对话记忆管理](#对话记忆管理)
  - [将检索融入对话](#将检索融入对话)
  - [自定义 ChatEngine](#自定义-chatengine)
- [代码文件说明](#代码文件说明)
- [关键知识点总结](#关键知识点总结)
- [实战练习](#实战练习)

---

## 本章简介

Query Engine 解决问题的范式是"一问一答"，它没有"您刚才问过什么"的概念，也没办法理解"那……"、"它……"这类**指代性表达**。而 Chat Engine 在此基础上补齐了三个关键能力：

1. **对话记忆**：把聊天历史保存到 `ChatMemoryBuffer`，让 LLM 拥有上下文。
2. **多轮检索**：不仅看当前问题，还结合历史检索知识库相关内容。
3. **交互式输出**：支持流式、异步的聊天体验，对接真实产品。

用一个比喻概括：**Query Engine 是"提问-回答"的接口，Chat Engine 是"持续对话"的产品级接口**。Chat Engine 在内部依然会用到 Index、Retriever、QueryEngine 这些基础组件，因此它是前八天的自然进阶。

---

## 学习目标

完成本章后，你应能够：

- 理解 Chat Engine 与 Query Engine 的本质区别（记忆 vs 无记忆）
- 掌握 `ChatMemoryBuffer` 的配置、读写与重置
- 区分并选用三种 Chat Engine：`SimpleChatEngine` / `ContextChatEngine` / `CondenseQuestionChatEngine`
- 通过 `index.as_chat_engine(chat_mode=...)` 一行创建可用的聊天引擎
- 使用 `chat()` / `stream_chat()` / `achat()` / 处理 `AgentChatResponse`
- 设计多用户会话隔离与记忆管理的生产方案
- 通过继承 `BaseChatEngine` 自定义聊天引擎

---

## 理论知识

### Chat Engine 概念

**Chat Engine 是支持多轮对话记忆的问答引擎。** 它与 Query Engine 的差异如下：

| 维度 | Query Engine | Chat Engine |
|------|-------------|-------------|
| 交互形式 | 单轮（一次一问） | 多轮（连续对话） |
| 对话记忆 | 无，每次请求独立 | 有，保存在 `ChatMemoryBuffer` |
| 指代理解 | 无法识别"那/它/刚才" | 可通过压缩问题识别 |
| 返回类型 | `Response` | `AgentChatResponse`（含对话历史） |
| 典型场景 | 搜索、一次性问答 | 客服、辅助写作、交互式知识库 |

Chat Engine 在内部并不重新发明轮子，它仍然是"检索 + 合成"，只是把**记忆**这件关键事管了起来。

### ChatMemoryBuffer 对话记忆

`ChatMemoryBuffer` 是**保存对话历史的消息缓冲区**，负责"记住"每一轮 user / assistant 消息。它是记忆的核心载体。

```python
from llama_index.core.memory import ChatMemoryBuffer

# 用默认配置创建一个缓冲，往往再指定 token_limit
memory = ChatMemoryBuffer.from_defaults(token_limit=4000)

# 自定义历史消息（用于多用户会话恢复等场景）
from llama_index.core.llms import ChatMessage, MessageRole

history = [
    ChatMessage(role=MessageRole.USER, content="你好"),
    ChatMessage(role=MessageRole.ASSISTANT, content="你好，我是 DataIQ 助手"),
]
memory = ChatMemoryBuffer.from_defaults(
    token_limit=4000,
    chat_history=history,
)
```

要点：

- `token_limit`：记忆允许占用的最大 Token 数。超限后早期消息会被淘汰，防止上下文爆炸导致超模型上下文窗口。
- `chat_history`：初始化时的历史消息列表（`List[ChatMessage]`）。
- 对话记忆天然结合了 **Token 限制**：既提供上下文，又控制成本。

### ChatEngine 类型

LlamaIndex 内置了多种 ChatEngine / chat_mode，重点掌握下面三种：

**① SimpleChatEngine——无检索纯 LLM 对话**

不接检索，纯粹把历史交给 LLM 生成回复。适合闲聊、文案、头脑风暴。

```python
from llama_index.core.chat_engine import SimpleChatEngine

engine = SimpleChatEngine.from_defaults()
```

**② ContextChatEngine——(每轮检索 + 记忆) 知识问答核心**

每次 `chat()` 先用 **当前 query** 检索知识库，把命中的上下文与记忆一起交给 LLM 合成答案并附带引用来源。这是企业知识库问答的标配。

```python
from llama_index.core.indices.vector_store import VectorStoreIndex

index = VectorStoreIndex.from_documents(docs)
engine = index.as_chat_engine(chat_mode="context")
```

**③ CondenseQuestionChatEngine——(压缩问题 → 检索) 面向追问/指代**

先把**多轮问题 + 历史**压缩成一个独立的单轮查询（`condense_question`），再用这个查询做检索。天然擅长"那价格呢""再展开讲讲"这类**指代和追问**。

```python
engine = index.as_chat_engine(chat_mode="condense_question")
```

**三者对比：**

| 引擎 | 是否检索 | 如何用记忆 | 适用场景 | 对追问 |
|------|---------|-----------|---------|--------|
| SimpleChatEngine | 否 | 全量记忆直接喂 LLM | 闲聊、纯文本对话 | 依赖模型能力 |
| ContextChatEngine | 是（每轮检索） | 记忆 + 检索结果喂 LLM | 知识库多轮问答（推荐） | 一般 |
| CondenseQuestionChatEngine | 是（压缩后检索） | 先压缩问题，再检索 | 强追问、强指代场景 | 强 |

### 创建 ChatEngine

最常用是从索引创建：

```python
engine = index.as_chat_engine(
    chat_mode="context",
    memory=my_memory,               # 可选，自定义记忆缓冲
    verbose=True,                   # 可选，打印跟踪
)
```

打开源码，`as_chat_engine` 会自动还 `AssistantChatEngine`、`ReActChatEngine` 等由工具/Agent 驱动的模式，它们随后续 Agent 板块讲解。这里我们聚焦上文三种，"best" 模式会尽量选择最佳现成配置。

### chat() 方法

对话的核心交互方式：

```python
response = engine.chat("请问 DataIQ 如何接入业务数据？")
print(response.response)                     # 文本答案
for node in response.source_nodes:           # 引用来源
    print(node.node.metadata.get("file_name"))
```

- `engine.chat(query)`：多轮聊天，返回 `AgentChatResponse`。
- `AgentChatResponse` 关键字段：`response`（答案文本）与 `source_nodes`（引用节点）。
- 对话历史由引擎内部维护在 `chat_history` 中。

### 流式聊天

真实产品需要"打字机效应"，用户体验更好：

```python
stream_resp = engine.stream_chat("介绍一下 DataIQ")
for token in stream_resp.response_gen:     # 逐 token 输出
    print(token, end="", flush=True)

# 异步
resp = await engine.achat("异步对话")
async for token in (await engine.astream_chat("异步流式")):
    print(token, end="", flush=True)
```

### 对话记忆管理

- **读取历史**：`engine.chat_history`（`List[ChatMessage]`）。
- **清空对话**：`engine.reset()`——开始全新会话。
- **自定义历史**：在构建 `ChatMemoryBuffer` 时传入 `chat_history`。
- **多用户会话隔离**：为每个用户独立创建 Chat Engine / Memory 实例（不要在全局共享一个 `chat_history`）。
- **记忆持久化**：把 `chat_history` 导出（序列化为 ChatMessage 列表）存到库中，下次会话时恢复。

### 将检索融入对话

`ContextChatEngine` 的每一轮都会用当前问题检索索引，因此：

- 答案可带 `source_nodes`，作为引用回给用户（提升可信度）。
- 检索质量（可参考 Day06）直接影响对话质量。
- 与 Day07 的 QueryEngine 一致，这里依然返回检索来源。

### 自定义 ChatEngine

继承 `BaseChatEngine`，自行实现记忆与检索逻辑，适合深度定制的场景（例如：混合上下文 + 自定义打分）：

```python
from llama_index.core.chat_engine.types import BaseChatEngine
from llama_index.core.llms import ChatMessage
from llama_index.core.schema import NodeWithScore

class MyChatEngine(BaseChatEngine):
    @property
    def chat_history(self) -> list[ChatMessage]:
        return self._memory.get_all()

    def reset(self) -> None:
        self._memory.reset()

    def chat(self, message: str, **kwargs) -> "AgentChatResponse":
        # 自行实现：检索 + 记忆 + 合成
        ...

    def stream_chat(self, message: str, **kwargs):
        ...
```

> 完整可运行的简化示例见 `Code/04_stream_chat.py` 与 `03_chat_memory.py` 的辅助类；自定义引擎的精简演示请见 `01_context_chat.py` 中检索逻辑的封装思路。

---

## 代码文件说明

| 文件 | 说明 | 核心 API |
|------|------|---------|
| `01_context_chat.py` | 上下文聊天引擎：DataIQ 多轮知识问答 | `index.as_chat_engine(chat_mode="context")`、`chat()`、`source_nodes` |
| `02_condense_chat.py` | 压缩问题聊天引擎：展示"那价格呢"如何被压缩成完整查询 | `chat_mode="condense_question"` |
| `03_chat_memory.py` | 对话记忆：缓冲配置、token_limit、读取/重置/自定义历史 | `ChatMemoryBuffer`、`engine.reset()`、`chat_history` |
| `04_stream_chat.py` | 流式聊天：打字机效果、异步流式 | `stream_chat()`、`achat()`、`astream_chat()` |

> 运行前：在 `.env` 中配置 `OPENAI_API_KEY`（`pip install llama-index python-dotenv`）。

---

## 关键知识点总结

### ChatEngine 类型对比表

| 类型 | 检索 | 记忆 | 追问 | 一句话 |
|------|------|------|------|--------|
| SimpleChatEngine | ❌ | ✅ | 弱 | 纯对话 |
| ContextChatEngine | ✅ | ✅ | 中 | 知识问答首选 |
| CondenseQuestionChatEngine | ✅（压缩后） | ✅ | 强 | 追问/指代首选 |

### chat_mode 速查

| 值 | 行为 |
|----|------|
| `best` | 尽量选择最优已支持配置 |
| `context` | 每轮检索 + 记忆（推荐知识库） |
| `condense_question` | 先压缩问题再检索 |
| `react` / `agent` | 引入工具/Agent（后续板块） |

### ChatMemoryBuffer 用法

```python
m = ChatMemoryBuffer.from_defaults(
    token_limit=4000,
    chat_history=[ChatMessage(role=MessageRole.USER, content="你好")],
)
```

### chat vs query 对比

| 能力 | Query (`as_query_engine`) | Chat (`as_chat_engine`) |
|------|--------------------------|--------------------------|
| 记忆 | 无 | 有（ChatMemoryBuffer） |
| 多轮 | ❌ | ✅ |
| 返回 | `Response` | `AgentChatResponse` |
| 引用 | `source_nodes` | `source_nodes` |

### 对话记忆管理最佳实践

- 按用户隔离 Memeory 实例，不全局共享 `chat_history`。
- 用 `token_limit` 控制上下文长度，结合成本与质量权衡。
- 需要跨登录会话时对 `chat_history` 做序列化持久化。
- 对强追问场景优先 `condense_question`，对普通知识问答优先 `context`。

---

## 实战练习

1. **改造知识库**：把自己的一份文档索引化，用 `chat_mode="context"` 连续问至少 5 轮（含一次指代性追问），观察答案是否结合了上下文，并打印每轮的 `source_nodes`。
2. **对比追问**：先问"报销流程是什么"，再问"那需要几天"，分别在 `context` 和 `condense_question` 两种模式下运行，对比两种引擎对指代的处理差异。
3. **记忆持久化**：基于 `03_chat_memory.py` 实现"会话导出与恢复"——把 `chat_history` 保存到 JSON 文件，再新建引擎时用 `chat_history` 参数载入，验证恢复后仍能衔接上下文。