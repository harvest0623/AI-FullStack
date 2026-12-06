# Day14 - 数据库设计、JSON 与性能优化

> 本章节是 PostgreSQL 模块的收官实战。掌握数据库设计范式、JSONB/JSON 高效查询与 GIN 索引、全文检索（tsvector），并给出性能调优清单与 AI 应用（RAG、pgvector）落地思路。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 数据库设计范式](#21-数据库设计范式)
  - [2.2 JSON 与 JSONB](#22-json-与-jsonb)
  - [2.3 JSONB 查询与 GIN 索引](#23-jsonb-查询与-gin-索引)
  - [2.4 全文检索 tsvector](#24-全文检索-tsvector)
  - [2.5 性能调优清单](#25-性能调优清单)
  - [2.6 与 AI 应用结合：pgvector 与 RAG](#26-与-ai-应用结合pgvector-与-rag)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 范式 vs 反范式](#31-范式-vs-反范式)
  - [3.2 JSONB vs JSON 性能](#32-jsonb-vs-json-性能)
  - [3.3 全文检索 vs LIKE](#33-全文检索-vs-like)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习)
- [六、模块总结](#六模块总结)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **设计规范化数据库**：熟悉一至三范式及何时反范式。
2. **JSON/JSONB**：区别、存储半结构化数据、高效查询。
3. **全文检索**：`tsvector`/`tsquery`、`to_tsvector`、GIN 优化。
4. **性能调优**：执行计划、索引、VACUUM、优化配置。
5. **对接 AI**：理解 pgvector 在 RAG 中的作用。

---

## 二、理论知识

### 2.1 数据库设计范式

- **1NF**：字段不可再分（原子性）。
- **2NF**：在 1NF 基础上，非主键字段完全依赖主键（消除部分依赖）。
- **3NF**：非主键字段不传递依赖主键（消除传递依赖，避免冗余）。
- 实际工程常采取**适度反范式**（冗余冗余列/预聚合）换取查询性能。

### 2.2 JSON 与 JSONB

- `json`：原样存储文本，保留格式、可重复键，查询时重新解析，略慢。
- `jsonb`：**二进制存储**、自动排序去重键，查询更快，是推荐类型。

```sql
CREATE TABLE docs(
  id SERIAL PRIMARY KEY,
  data JSONB NOT NULL DEFAULT '{}'
);
INSERT INTO docs(data) VALUES
  ('{"tags":["pg","db"], "user":{"id":1, "city":"北京"}}');
```

### 2.3 JSONB 查询与 GIN 索引

常用操作符：`->`（JSON）、`->>`（text）、`@>`（包含）、`?`（存在键）、`#>`/`#>>`（路径）：

```sql
-- 键值提取
SELECT data->>'city' AS city FROM docs;

-- 包含查询（对象整体匹配）
SELECT * FROM docs WHERE data @> '{"city":"北京"}';

-- 存在性：路径操作
SELECT data #>> '{user,id}' FROM docs;

-- GIN 索引加速 JSONB 包含查询
CREATE INDEX idx_docs_data ON docs USING GIN (data);
```

### 2.4 全文检索 tsvector

全文检索按「词」搜索并支持词形、排名，优于 `LIKE '%xx%'`：

```sql
-- 建词向量列（或表达式索引）
ALTER TABLE docs ADD COLUMN fts tsvector
GENERATED ALWAYS AS (to_tsvector('english', coalesce(data->>'body',''))) STORED;

-- 查询
SELECT * FROM docs
WHERE fts @@ to_tsquery('english', 'database & learning');

-- 表达式上建 GIN 索引
CREATE INDEX idx_docs_fts ON docs USING GIN (fts);
```

常用：`to_tsvector(lang, text)`、`plainto_tsquery`、`ts_rank`、`ts_headline`。

### 2.5 性能调优清单

- 建合适索引（B-tree/GIN/GiST/BRIN/表达式/部分/覆盖）。
- 用 `EXPLAIN (ANALYZE, BUFFERS)` 分析瓶颈。
- 定期 `VACUUM`/`ANALYZE`（自动化小表，必要时 autovacuum 细化）。
- 避免函数包裹列、前导通配、隐式转换。
- 合理配置 `shared_buffers`/`work_mem`/`effective_cache_size`。
- 分页用「键集分页」（WHERE id > last）替代 OFFSET 大翻页。

### 2.6 与 AI 应用结合：pgvector 与 RAG

- **pgvector** 扩展让 PG 支持向量列与余弦/欧氏距离检索，是 RAG 落地基石。
- 流程：文档切块 → 嵌入（embedding）→ 存入 `vector` 列 → 查询时按相似度 `ORDER BY embedding <-> qvec LIMIT k`。
- 相比专用向量库，PG 统一了「结构化数据 + 向量 + 元数据」访问。

```
CREATE EXTENSION vector;   -- 需安装
CREATE TABLE emb(id serial, content text, vec vector(1536));
INSERT ... ORDER BY vec <=> $qvec LIMIT 5;
```

---

## 三、核心概念解析

### 3.1 范式 vs 反范式

| 方案 | 优点 | 缺点 |
| --- | --- | --- |
| 3NF 规范化 | 无冗余、一致 | 多表 join、慢 |
| 反范式 | 查询快 | 冗余、更新需维护 |

工程上：写入少删改多选 3NF；读多写少可适度冗余/预聚合。

### 3.2 JSONB vs JSON 性能

- `jsonb` 占用稍大（有结构），但查询/索引/比较更快。
- `json` 保留原文与可重复键，适合「只需原样存取」。
- 业务查询型 JSON 无脑选 `jsonb`。

### 3.3 全文检索 vs LIKE

| 维度 | LIKE '%xx%' | 全文检索 |
| --- | --- | --- |
| 是否走索引 | 前导通配无法走 | 可走 GIN |
| 词形/多语言 | 无 | 支持词干、语言 |
| 排名 | 无 | ts_rank 排序 |
| 中文支持 | 字符匹配 | 需分词器扩展（如 zhparser） |

简单模糊搜用 LIKE；专业搜索用全文检索/外部引擎。

---

## 四、关键知识点总结

- **范式**：1NF/2NF/3NF，适度反范式提速。
- **JSONB**：二进制、推荐；查 `@>`、`->>`、`#>>`。
- **GIN 索引导JSONB/数组/全文**。
- **全文检索**：tsvector/tsquery/to_tsquery/ts_rank。
- **调优**：EXPLAIN、索引覆盖、VACUUM、键集分页。
- **pgvector**：向量相似度检索，RAG 基石。

---

## 五、实战练习

### 练习一：01-jsonb-gin.sql —— JSONB 与 GIN 索引

**任务描述**：建含 JSONB 的表，插入/查询/包含/路径操作，建 GIN 索引。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day14 - 数据库设计JSON与性能优化/Code/01-jsonb-gin.sql"
```

### 练习二：02-fulltext.sql —— 全文检索

**任务描述**：建 tsvector 列/表达式，`to_tsquery` 检索并按相关性排序。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day14 - 数据库设计JSON与性能优化/Code/02-fulltext.sql"
```

### 练习三：优化与 AI 落地思考

为一张百万级订单表设计索引与调优方案；思考如何用 pgvector 落地一个知识库 RAG 检索。

---

## 六、模块总结

恭喜完成 PostgreSQL 模块！你已掌握：

- **建库与建模**：Schema、数据类型、约束、JSONB。
- **数据操作**：DML、DQL、聚合、多表连接、子查询、CTE/递归。
- **分析能力**：窗口函数、内置函数。
- **性能**：索引体系、EXPLAIN、事务/MVCC、锁。
- **工程**：视图/函数/触发器、权限/RLS、备份恢复、Python 连接。
- **AI 落地**：JSONB 半结构化存储、全文检索、pgvector RAG 思路。

下一步可学习 **Redis**（缓存层）、**NestJS/Prisma**（类型安全的 ORM 访问 PG），或 **VectorDB / Docker** 专项。各板块相互独立，可按需跳读。

---

## 下节预告

PostgreSQL 模块到此结束。接下来可进入 **Redis**、**NestJS/Prisma**、**VectorDB** 或 **Docker** 等后续板块，构建完整的 AI 全栈数据库与后端能力。