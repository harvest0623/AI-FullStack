# LlamaIndex 学习指南

> 系统化掌握 LlamaIndex 数据框架，构建基于私有数据的 LLM 应用

> 共 12 天，覆盖从数据模型、加载、解析、索引、检索、查询到 Workflows 编排、可观测性与生产部署的完整数据框架知识体系

---

## 目录

- [板块定位](#板块定位)
- [前置要求](#前置要求)
- [学习路线图](#学习路线图)
- [示例项目](#示例项目)
- [每日内容详表](#每日内容详表)
- [目录结构](#目录结构)
- [学习建议](#学习建议)
- [如何运行代码](#如何运行代码)
- [知识点速查](#知识点速查)
- [后续板块](#后续板块)

---

## 板块定位

本板块是全栈学习系列的 **LLM 数据框架核心**。LlamaIndex 是与 LangChain 并列的另一个主流 LLM 框架，专注解决一个核心问题：**如何让 LLM 连接、索引和查询私有数据**。它把"加载数据 → 解析节点 → 构建索引 → 检索查询 → 合成响应"这一整套数据管道封装为模块化组件，是构建 RAG 类应用（文档问答、知识库、语义搜索）的最成熟框架之一。

**与 LangChain/LangGraph 的关系**：LangChain 偏重"工具链与编排"，LlamaIndex 偏重"数据连接与索引"。两者可互补——LlamaIndex 的 QueryEngine/Retriever 亦可接入 LangChain，也可用 LlamaIndex 自带的 Workflows 编排。本板块聚焦 LlamaIndex 框架本身。

**与 RAG 板块的关系**：RAG（检索增强生成）是一种架构，LlamaIndex 是实现该架构的框架之一。本板块讲述 LlamaIndex 的各种组件能力；RAG 系统的整体架构设计与进阶（如混合检索、重排序、高级 RAG 模式）将在后续 RAG 独立板块深入。

**学习目标**：完成本板块后，你应能：
- 理解 LlamaIndex 的架构设计（数据框架：Load → Parse → Index → Query）
- 用 `Document` / `Node` 建模数据
- 用各种 Loader / Reader 加载多格式数据
- 用 Node Parser 解析和转换文档
- 构建向量索引与向量存储
- 使用多种 Retriever 检索节点
- 使用 Query Engine 完成问答/语义搜索
- 定制 Response Synthesizer 合成响应
- 使用 Chat Engine 实现多轮对话
- 用 Workflows 编排多步骤数据流程
- 配置可观测性与评估（Observe → Evaluate）
- 将 LlamaIndex 应用部署到生产环境

**设计原则**：
- 知识点梳理为主，每天独立成章，含理论 + 可执行 Python 代码 + 实战练习
- 全程围绕统一的**企业知识库问答 `DataIQ`** 项目展开
- 所有代码基于 LlamaIndex 0.6+/0.7+（最新稳定版），可在 Python 3.10+ 直接运行
- 紧扣数据框架视角，为后续 RAG / Agent 板块铺垫

---

## 前置要求

| 能力 | 要求 | 说明 |
|------|------|------|
| Python | 必须 | 类型注解、异步、类 |
| LLM 基础 | 已完成更佳 | 理解 ChatModel/Embedding/Token |
| Embedding | 了解 | 向量化与相似度 |
| LangChain | 了解更佳 | 有助于对比理解 |

**环境准备**：
- Python 3.10+
- `pip install llama-index` (含核心 + 基础集成)
- 额外集成：`llama-index-readers-file` / `llama-index-vector-stores-chroma` / `llama-index-embeddings-openai` 等
- 至少一个 LLM API Key（OpenAI / Anthropic / 国内模型）

---

## 学习路线图

```
┌─────────────────────────────────────────────────────────────────┐
│                  LlamaIndex 学习路线（12天）                     │
└─────────────────────────────────────────────────────────────────┘

阶段一：数据基础（Day01-Day04）
┌──────────┬──────────┬──────────┬──────────┐
│ Day01    │ Day02    │ Day03    │ Day04    │
│ 概述与   │ Document │ 数据加载  │ 节点解析  │
│ 环境搭建 │ 与Node   │ Loaders  │ 与转换    │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┘
     │          │          │          │
     ▼          ▼          ▼          ▼
阶段二：索引与检索（Day05-Day08）
┌──────────┬──────────┬──────────┬──────────┐
│ Day05    │ Day06    │ Day07    │ Day08    │
│ 索引与   │ Retriever│ 查询引擎  │ 响应合成  │
│ 向量存储 │ 检索器   │           │          │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┘
     │          │          │          │
     ▼          ▼          ▼          ▼
阶段三：交互与编排（Day09-Day10）
┌──────────────────┬──────────────────┐
│ Day09            │ Day10            │
│ 聊天引擎         │ Workflows        │
│ Chat Engine      │ 工作流编排        │
└──────────────────┴──────────────────┘
阶段四：生产（Day11-Day12）
┌──────────────────┬──────────────────┐
│ Day11            │ Day12            │
│ 可观测性与评估     │ 生产部署与最佳实践│
└──────────────────┴──────────────────┘
```

---

## 示例项目

本板块全程围绕一个**企业知识库问答系统 `DataIQ`** 展开，逐步用 LlamaIndex 构建完整的、生产可用的知识检索问答应用。

### 项目结构

```
dataiq/
├── pyproject.toml
├── config.yaml                ← 配置（模型/存储/索引参数）
├── data/                      ← 原始文档（pdf/md/txt/csv）
├── src/
│   └── dataiq/
│       ├── __init__.py
│       ├── config.py          ← 配置加载
│       ├── loaders.py         ← 数据加载器封装
│       ├── parsers.py         ← 节点解析器封装
│       ├── index_builder.py   ← 索引构建
│       ├── retriever.py       ← 检索器
│       ├── query_engine.py    ← 查询引擎
│       ├── chat_engine.py     ← 聊天引擎
│       ├── workflow.py        ← 工作流编排
│       ├── evaluate.py        ← 评估
│       └── server/            ← API 服务
│           └── api.py
├── tests/
└── scripts/
```

> 各天的代码围绕这个项目逐步构建，从数据加载到生产部署完整演进。

---

## 每日内容详表

### 阶段一：数据基础

#### Day01 - LlamaIndex概述与环境搭建
- **核心**：LlamaIndex 定义与发展、核心定位（LLM 数据框架 Connecting LLMs with Data）、与 LangChain/LlamaHub/LlamaCloud 生态、核心数据管道（Load → Parse → Index → Query）、Terminology（Document/Node/Index/Retriever/Response/Synthesizer）、与 LangChain 对比、安装配置、第一个程序（加载/建立索引/查询三步）、Settings 配置（llm/embed_model/node_parser）、环境变量与 API Key
- **代码**：`01_hello_llama.py`（第一个程序）/ `02_environment_setup.py`（环境检查）/ `03_settings.py`（Settings 配置）/ `README.md`（环境搭建指南）
- **重点**：数据管道四步、Settings 全局配置

#### Day02 - Document与Node数据模型
- **核心**：Document 概念（数据最小单元 + metadata）、Document 创建、元数据 metadata 管理（自定义/来源/时间）、Node 概念（切分后的检索单元）、Document → Node 关系、Node 的属性（text/node_id/metadata/relationships）、TextNode / ImageNode / IndexNode、Node Relationships 节点关系、Document 与 Node 的转换清理、metadata 在检索中的作用
- **代码**：`01_document_basics.py`（Document 创建与元数据）/ `02_node_basics.py`（Node 属性与创建）/ `03_metadata_management.py`(元数据管理)/`README.md`（数据模型指南）
- **重点**：Node 的 text + metadata、Document→Node 关系

#### Day03 - 数据加载Loaders
- **核心**：Loader/Reader 概念、SimpleDirectoryReader（通用目录加载）、文件类型支持（pdf/txt/md/csv/docx/pptx 等）、各专区 Reader（llama-index-readers-file: PDFReader/DocxReader/CsvReader 等）、LlamaHub 社区集成（数百种：网页/Database/API/Notion 等）、WebPageReader / StringReader / 自定义 Loader、load_data() 返回 Document 列表、Reader 的解析配置、批量加载多文件
- **代码**：`01_simple_reader.py`（通用目录加载）/ `02_file_readers.py`（各格式 Reader）/ `03_web_reader.py`（网页与字符串加载）/ `04_custom_loader.py`（自定义 Loader）/`README.md`（数据加载指南）
- **重点**：SimpleDirectoryReader、各文件类型 Reader

#### Day04 - 节点解析Node Parsers与转换
- **核心**：Node Parser 概念（Document 切分为 Node）、SentenceSplitter（默认基于句子）、TokenTextSplitter、SentenceWindowNodeParser（句子窗口）、SemanticSplitterNodeParser（语义切分）、HierarchicalNodeParser（层级切分）、按块/按 chunk_size 等参数、Metadata Extractor（元数据提取：关键词/实体/摘要）、NodeTransform（转换管道）、自定义 Parser、切分参数调优（chunk_size/chunk_overlap）
- **代码**：`01_sentence_splitter.py`（句子切分）/ `02_semantic_splitter.py`（语义切分）/ `03_metadata_extractor.py`（元数据提取）/ `04_custom_parser.py`（自定义 Parser）/`README.md`（节点解析指南）
- **重点**：SentenceSplitter、SemanticSplitterNodeParser

---

### 阶段二：索引与检索

#### Day05 - 索引Index与向量存储
- **核心**：Index 概念（组织 Node 便于检索的抽象）、Index 类型概览（SummaryIndex / VectorStoreIndex / KeywordTable / TreeIndex / KnowledgeGraphIndex）、VectorStoreIndex（最常用）、Index.from_documents()/from_nodes() 流程、存储上下文 StorageContext、向量存储 VectorStore（内存 vs Chroma vs Milvus vs Pinecone/Milvus）、embed_model 配置、持久化（persist_dir / 加载）、与 Retriever/Query 的衔接、文档增量更新（insert/refresh）
- **代码**：`01_vector_index.py`（向量索引构建）/ `02_storage_context.py`（存储上下文与持久化）/ `03_vector_stores.py`（多种向量存储）/ `04_index_update.py`（增量更新）/`README.md`（索引与向量存储指南）
- **重点**：VectorStoreIndex 构建流程、持久化与加载

#### Day06 - Retriever检索器
- **核心**：Retriever 概念（根据查询返回相关 Node）、index.as_retriever()、VectorIndexRetriever（相似度检索）、参数（similarity_top_k）/ 流式检索、多种 Retriever（BM25Retriever 关键词 / SemanticRetriever / 混合检索）、自定义 Retriever（重叠/联合检索）、Retriever 与 Query Engine 的关系、检索结果 Relevance 排序、NodeWithScore（node+score）
- **代码**：`01_vector_retriever.py`（向量检索）/ `02_bm25_retriever.py`（BM25 关键词检索）/ `03_hybrid_retriever.py`（混合检索）/ `04_custom_retriever.py`（自定义 Retriever）/`README.md`（检索器指南）
- **重点**：VectorIndexRetriever、混合检索

#### Day07 - 查询引擎Query Engine
- **核心**：Query Engine 概念（整合检索+合成的一站式查询接口）、index.as_query_engine()、QueryEngine 组成（Retriever + Response Synthesizer + Postprocessor）、Response 对象（response/source_nodes）、查询参数（text_qa_template / response_mode）、流式查询（stream 查询）、结构化输出、查询转换（Query Transform：重写/拆解请求）、QueryPipeline（多步骤查询编排）
- **代码**：`01_query_engine.py`（查询引擎基础）/ `02_streaming_query.py`（流式查询）/ `03_query_transform.py`（查询转换）/ `04_query_pipeline.py`（查询管道）/`README.md`（查询引擎指南）
- **重点**：as_query_engine()、Response/source_nodes、Query Pipeline

#### Day08 - 响应合成Response Synthesizer
- **核心**：Response Synthesizer 概念（用检索到的 Node 生成回答）、response_mode 详解（refine 精炼 / compact 压缩 / tree_summarize 树摘要 / accumulate 累积 / no_text / simple_summarize）、text_qa_template 自定义 Prompt、合成质量优化、Postprocessor 后处理器（NodePostprocessor: SimilarityPostprocessor/KeywordNodePostprocessor/metadata 过滤）、自定义 Synthesizer、服务上下文与 Prompt 定制
- **代码**：`01_response_modes.py`（response_mode 对比）/ `02_custom_prompt.py`（定制 Prompt）/ `03_postprocessor.py`（后处理器）/ `04_custom_synthesizer.py`（自定义合成）/`README.md`（响应合成指南）
- **重点**：response_mode 各模式、NodePostprocessor

---

### 阶段三：交互与编排

#### Day09 - 聊天引擎Chat Engine
- **核心**：Chat Engine 概念（多轮对话式问答）、有记忆的对话（对话历史）、upstream vs 索引、ChatEngine 类型（ContextChatEngine / CondenseQuestionChatEngine / SimpleChatEngine）、chat() / achat() / stream_chat()、对话记忆管理（ChatMemoryBuffer）、将检索结果融入对话、与 Query Engine 对比、自定义 ChatEngine、stream 聊天
- **代码**：`01_context_chat.py`（上下文聊天引擎）/ `02_condense_chat.py`（压缩问题聊天引擎）/ `03_chat_memory.py`（对话记忆）/ `04_stream_chat.py`（流式聊天）/`README.md`（聊天引擎指南）
- **重点**：ContextChatEngine、对话记忆、stream_chat

#### Day10 - Workflows工作流编排
- **核心**：Workflows 概念（LlamaIndex 的事件驱动编排原语）、Event 事件 / Step 步骤、@step 装饰器定义步骤、StartEvent / StopEvent、workflow.run() 触发、事件在步骤间流转、条件分支与循环、并发步骤、Workflows vs QueryPipeline 对比、与 LangGraph 对比、Agent 前缀（后续 Agent 板块深入）、中断与错误处理、持久化
- **代码**：`01_workflow_basics.py`（第一个工作流）/ `02_wf_condition_loop.py`（条件分支与循环）/ `03_wf_parallel.py`（并发步骤）/ `04_custom_events.py`（自定义事件编排）/`README.md`（工作流编排指南）
- **重点**：@step 装饰器、事件流转、条件循环

---

### 阶段四：生产

#### Day11 - 可观测性与评估
- **核心**：评估在 LlamaIndex 中的作用（Observe → Evaluate）、Evaluator 概念、内置 Evaluator（FaithfulnessEvaluator 忠实性 / RelevancyEvaluator 相关性）、基于 LLM 的评估、evaluate_response_quality 工具、评估指标（answer vs reference）、数据集（LabelledRagDataset）、批量评估、可观测性（LlamaTrace / OpenTelemetry / Langfuse / Arize Phoenix）、prompt 评估、评估结果报告
- **代码**：`01_evaluators.py`（内置评估器）/ `02_custom_eval.py`（自定义评估）/ `03_dataset_eval.py`（批处理数据集评估）/ `04_observability.py`(可观测性配置)/`README.md`（可观测性与评估指南）
- **重点**：FaithfulnessEvaluator、RelevancyEvaluator、批量评估

#### Day12 - 生产部署与最佳实践
- **核心**：LlamaIndex 生产架构设计、配置管理（Settings/config）、异步与并发、缓存（LLM 缓存/索引缓存）、错误处理与重试、安全（数据治理/Prompt 注入/过滤）、FastAPI 封装 API、LLM 服务（LlamaCloud /部署）、Docker 部署、CI/CD（索引重建/测试）、成本优化（Embedding/Token）、监控、最佳实践总结
- **代码**：`01_architecture.py`（生产架构实现）/ `02_fastapi_service.py`（FastAPI 封装）/ `03_docker_deploy.py`（Docker 部署配置生成）/ `04_best_practices.py`（综合最佳实践示例）/`README.md`（生产部署完整指南）
- **重点**：FastAPI 封装、配置管理、索引运维、最佳实践

---

## 目录结构

```
LlamaIndex/
├── README.md                              ← 本文件（板块总入口）
├── Day01 - LlamaIndex概述与环境搭建/
│   ├── README.md                          ← 当天学习文档
│   └── Code/                              ← 当天 Python 代码
│       ├── 01_hello_llama.py
│       ├── 02_environment_setup.py
│       ├── 03_settings.py
│       └── README.md
├── Day02 - Document与Node数据模型/
│   ├── README.md
│   └── Code/
│       ├── 01_document_basics.py
│       ├── 02_node_basics.py
│       ├── 03_metadata_management.py
│       └── README.md
├── ...（Day03-Day11 同构）...
└── Day12 - 生产部署与最佳实践/
    ├── README.md
    └── Code/
        ├── 01_architecture.py
        ├── 02_fastapi_service.py
        ├── 03_docker_deploy.py
        ├── 04_best_practices.py
        └── README.md
```

**结构约定**：
- 每个 `DayXX` 文件夹下有**根级** `README.md`（学习文档）
- 代码文件统一放在 `Code/` 子文件夹内，均为 `.py` 文件（可直接 `python file.py` 运行）
- 部分天数含配置文件（`.yaml` / `.json` / `requirements.txt`）

---

## 学习建议

### 推荐学习节奏

| 节奏 | 适合人群 | 每天投入 | 完成周期 |
|------|---------|---------|---------|
| 激进 | 全职学习 | 4-6 小时 | 约 2-3 周 |
| 标准 | 业余学习 | 2-3 小时 | 约 4-5 周 |
| 保守 | 碎片时间 | 1 小时 | 约 2 月 |

### 学习方法论

1. **理解数据管道**：LlamaIndex 的核心是 Load→Parse→Index→Query 数据流
2. **动手跑示例**：每个示例都用真实文档实际运行，观察返回结果
3. **对比 LangChain**：对比两者处理同一任务的差异，加深理解
4. **关注 Setings**：全局 Settings 配置对行为和成本影响大
5. **逐步构建项目**：随学习推进完善 `DataIQ` 知识库问答
6. **查阅官方文档**：LlamaIndex 更新快，以官方文档为准

### 阶段性检查点

- **阶段一完成后**：能否用 Loader 加载数据、用 Parser 切分为 Node？
- **阶段二完成后**：能否构建索引、检索节点、用 Query Engine 完成问答？
- **阶段三完成后**：能否用 Chat Engine 多轮对话、用 Workflows 编排流程？
- **阶段四完成后**：能否评估系统质量、部署到生产并监控？

---

## 如何运行代码

### 环境准备

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate      # Windows

# 安装核心包
pip install llama-index
# 常用集成（按需）
pip install llama-index-readers-file       # 文件加载
pip install llama-index-vector-stores-chroma  # Chroma 向量库
pip install llama-index-embeddings-openai # OpenAI embedding
```

### 配置 API Key

```bash
cat > .env << 'EOF'
OPENAI_API_KEY=sk-xxxxxxxx
EOF
```

### 运行示例

```bash
# 运行指定天数的代码
python "Day01 - LlamaIndex概述与环境搭建/Code/01_hello_llama.py"

# 构建索引并保存（Day05）
python "Day05 - 索引Index与向量存储/Code/01_vector_index.py"

# 启动 FastAPI 服务
pip install fastapi uvicorn
uvicorn "Day12 - 生产部署与最佳实践/Code/02_fastapi_service:app" --reload
```

### 使用 Docker 运行

```bash
docker run -it --rm -v "$(pwd):/workspace" -w /workspace \
  --env-file .env python:3.12-slim \
  sh -c "pip install llama-index && python 'Day01 - LlamaIndex概述与环境搭建/Code/01_hello_llama.py'"
```

---

## 知识点速查

### LlamaIndex 核心数据管道速查

| 阶段 | 组件 | 作用 | 对应天数 |
|------|------|------|---------|
| Load | Loader/Reader | 加载原始数据 | Day03 |
| Parse | Node Parser | 切分为 Node | Day04 |
| Index | Index + VectorStore | 构建索引 | Day05 |
| Retrieve | Retriever | 检索相关 Node | Day06 |
| Query | QueryEngine + Synthesizer | 生成回答 | Day07/08 |
| Chat | ChatEngine | 多轮对话 | Day09 |
| Orchestrate | Workflow | 事件编排 | Day10 |
| Observe | Observability | 追踪 | Day11 |
| Evaluate | Evaluator | 质量评估 | Day11 |

### 数据模型速查

| 概念 | 定义 | 关键属性 |
|------|------|---------|
| Document | 数据最小单元 | text + metadata |
| Node | 切分后的检索单元 | text/node_id/metadata |
| TextNode | 文本节点 | 最常用 |
| NodeWithScore | 带相似度分数的 Node | node + score |

### Index 类型速查

| Index | 用途 | 适用场景 |
|-------|------|---------|
| VectorStoreIndex | 向量索引（最常用） | 语义检索/问答 |
| SummaryIndex | 顺序摘要 | 小型文档全量总结 |
| KeywordTableIndex | 关键词索引 | 精确关键词 |
| TreeIndex | 树形索引 | 大文档层级 |
| KnowledgeGraphIndex | 知识图谱索引 | 关系推理 |

### response_mode 速查

| 模式 | 行为 | 适用 |
|------|------|------|
| refine | 逐 Node 精炼 | 高质量回答 |
| compact | 压缩后精炼 | 平衡质量与成本 |
| tree_summarize | 树形摘要合并 | 多 Node 总结 |
| accumulate | 拼接各回答 | 需要全部信息 |
| simple_summarize | 简单合并 | 快速回答 |
| no_text | 只检索不回答 | 仅获得节点 |

### ChatEngine 类型速查

| 引擎 | 行为 | 适用 |
|------|------|------|
| SimpleChatEngine | 无检索纯对话 | 单模型对话 |
| CondenseQuestionChatEngine | 先合并问题再检索 | 追问场景 |
| ContextChatEngine | 每轮检索+记忆 | 知识问答 |

### Workflows 概念速查

| 概念 | 说明 |
|------|------|
| Event | 步骤间传递的事件 |
| Step | 处理事件的函数（@step 装饰器） |
| StartEvent | 工作流入口事件 |
| StopEvent | 工作流出口事件 |
| Context | 共享上下文对象 |
| run() | 触发工作流 |

### Evaluator 速查

| Evaluator | 评估目标 | 说明 |
|-----------|---------|------|
| FaithfulnessEvaluator | 答案是否忠实于来源 | 防止幻觉 |
| RelevancyEvaluator | 回答是否切题 | 相关性 |
| CorrectnessEvaluator | 与参考答案对比 | 准确度 |
| ContextRelevancyEvaluator | 检索内容相关性 | 检索质量 |

---

## 后续板块

本板块完成后，推荐按以下顺序继续学习：

| 板块 | 与本板块的衔接 |
|------|--------------|
| **RAG** | 用 LlamaIndex/LangChain 的组件构建完整 RAG 系统与进阶模式 |
| **Agent** | 基于 LlamaIndex 的 Agent 与 Workflows 编排 |
| **LangChain** | 对比与互补的另一个框架 |
| **LLM** | 模型调用与 Embedding 基础 |
| **Prompt** | 查询 Prompt 与应答 Prompt 设计 |
| **Python** | 类型注解、异步、类 |

---

## 学习资源补充

> 以下为官方权威资源，遇到疑问时优先查阅

- [LlamaIndex 官方文档](https://docs.llamaindex.ai/) - 官方文档
- [LlamaHub](https://llamahub.ai/) - 社区集成市场（Loaders/Tools）
- [LlamaIndex GitHub](https://github.com/run-llama/llama_index) - 源码
- [LlamaIndex 例子库](https://github.com/run-llama/llama_index/tree/main/docs/docs/examples) - 官方示例
- [LlamaCloud](https://www.llamaindex.ai/) - 托管服务
- [LangChain 文档](https://python.langchain.com/docs/) - 对比框架

---

## 贡献与反馈

本学习手册为原创内容，参考 GitHub 优质仓库的文档风格但不复制任何内容。如发现错误或有改进建议，欢迎反馈。

**祝学习愉快，用 LlamaIndex 构建强大的数据 + LLM 应用！**