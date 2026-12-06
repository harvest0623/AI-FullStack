# PostgreSQL 数据库学习指南

> 系统化掌握 PostgreSQL——全球最先进的开源关系型数据库，从安装与基础 SQL 到高级特性（JSON/全文检索、CTE、窗口函数、物化视图、MVCC），构建生产级数据存储与查询能力
>
> 共 14 天，覆盖 PostgreSQL 全部核心机制与工程化实践

---

## 目录

- [板块定位](#板块定位)
- [前置要求](#前置要求)
- [学习路线图](#学习路线图)
- [每日内容详表](#每日内容详表)
- [目录结构](#目录结构)
- [学习建议](#学习建议)
- [如何运行代码](#如何运行代码)
- [知识点速查](#知识点速查)
- [后续板块](#后续板块)

---

## 板块定位

本板块是 AI 全栈学习系列的**数据库核心**。PostgreSQL 以其强大的功能、标准合规性与扩展性（JSON/JSONB、全文检索、PostGIS、向量扩展 `pgvector`）著称，是构建 AI 应用（RAG 向量库、知识存储、会话记录）的重要底座。

对 AI 全栈工程师，PostgreSQL 承担「数据之锚」的角色：

- 存储向量嵌入与元数据（配合 `pgvector` 做 RAG 检索）
- 保存 AI 应用的会话记录、用户数据、配置
- 作为 LangChain / LlamaIndex 的文档存储与非结构化数据处理节点
- 与 NestJS / Next.js 后端（TypeORM / Prisma）无缝协作

**学习目标**：完成本板块后，你应能：
- 理解 PostgreSQL 的体系架构、Schema 概念与核心特性
- 熟练编写 DDL / DML / DQL，掌握复杂连接、子查询与 CTE
- 运用窗口函数、聚合 `FILTER`、JSON/JSONB、数组等高级类型
- 掌握索引类型（B-tree/GIN/GiST）、执行计划 EXPLAIN 与性能调优
- 理解事务、隔离级别与 MVCC 并发控制机制
- 掌握权限管理、备份恢复与数据库设计规范
- 学会用 SQL/Python 与 PostgreSQL 交互，为 AI 全栈打底

**设计原则**：
- 知识点梳理为主，每天独立成章，含理论 + SQL 示例 + 实战练习
- 每个 Day 提供可直接在 psql / pgAdmin / Python 中运行的脚本
- 相对 MySQL 突出 PostgreSQL 独有的高级能力（JSONB、CTE、物化视图、执行计划）
- 每天开头直接进入章节简介，不做多余定位

---

## 前置要求

| 能力 | 要求 | 说明 |
|------|------|------|
| SQL 基础 | 了解 | 最基本的 SELECT / WHERE / INSERT 概念 |
| 数据库概念 | 了解 | 表、主键、外键、索引等基本术语 |
| Python | 可选 | 若使用 psycopg2 做连接演示（Day13 可选） |
| 终端操作 | 熟练 | 命令行工具 psql 的使用 |

**环境准备**：
- PostgreSQL 14+（推荐 15/16/17）
- psql 命令行客户端
- 可选：pgAdmin 4 图形工具、DBeaver
- 可选：Python 3 + psycopg2（用于连接示例）

---

## 学习路线图

```
┌─────────────────────────────────────────────────────────────────┐
│              PostgreSQL 数据库学习路线（14天）                    │
└─────────────────────────────────────────────────────────────────┘

阶段一：基础与建库（Day01-Day03）
┌──────────────┬──────────────┬──────────────┐
│  Day01 简介  │  Day02 DDL   │  Day03 数据  │
│  与环境安装  │  Schema 库表 │  类型与约束  │
└──────┬───────┴──────┬───────┴──────┬───────┘
       │              │              │
       ▼              ▼              ▼
阶段二：数据操作（Day04-Day06）
┌──────────────┬──────────────┬──────────────┐
│  Day04 DML   │  Day05 DQL   │  Day06 聚合  │
│  增删改RETURN│  查询与运算  │  分组FILTER  │
└──────┬───────┴──────┬───────┴──────┬───────┘
       │              │              │
       ▼              ▼              ▼
阶段三：高级查询（Day07-Day09）
┌──────────────┬──────────────┬──────────────┐
│  Day07 连接  │  Day08 子查询│  Day09 函数  │
│  JOIN/LATERAL│  与 CTE(WITH)│  窗口函数    │
└──────┬───────┴──────┬───────┴──────┬───────┘
       │              │              │
       ▼              ▼              ▼
阶段四：性能与并发（Day10-Day11）
┌──────────────┬──────────────┐
│  Day10 索引  │  Day11 事务  │
│  与执行计划  │  锁与MVCC    │
└──────┬───────┴──────┬───────┘
       │              │
       ▼              ▼
阶段五：工程与生产（Day12-Day14）
┌──────────────┬──────────────┬──────────────┐
│  Day12 视图  │  Day13 权限  │  Day14 设计  │
│  存储过程函数│  备份恢复    │  JSON/全文/调优│
└──────────────┴──────────────┴──────────────┘
```

---

## 每日内容详表

### 阶段一：基础与建库

#### Day01 - PostgreSQL 简介与环境安装
- **核心**：PostgreSQL 定位与特性、与 MySQL 对比、体系架构、psql/pgAdmin 安装、库配置、首个连接
- **代码**：环境检查 SQL 脚本、hello 查询脚本
- **重点**：理解 PostgreSQL 是功能最全面的开源关系型数据库

#### Day02 - DDL 与 Schema 模式
- **核心**：CREATE DATABASE / SCHEMA、表创建、级联约束、列约束、约束命名、｛table/column｝权限、ALTER/DROP
- **代码**：建库建表脚本
- **重点**：掌握 Schema 分层与约束体系

#### Day03 - 数据类型与约束
- **核心**：数值/字符串/日期类型、布尔、数组、JSON/JSONB、UUID、枚举、范围类型，NOT NULL/UNIQUE/CHECK/外键/PRIMARY KEY
- **代码**：类型与约束建表演示
- **重点**：熟悉 PostgreSQL 独特的高级类型

### 阶段二：数据操作

#### Day04 - DML 数据增删改
- **核心**：INSERT（多行/ON CONFLICT）、UPDATE、DELETE、RETURNING 子句、批量导入 COPY
- **代码**：DML 增删改脚本
- **重点**：掌握 `RETURNING` 与 `ON CONFLICT` 两大特色

#### Day05 - DQL 查询与运算符
- **核心**：SELECT 基础、WHERE 过滤、LIKE/ILIKE、排序、LIMIT/OFFSET、DISTINCT、CASE 表达式、类型转换
- **代码**：简单查询脚本
- **重点**：掌握常用查询算子与去重排序

#### Day06 - 聚合与分组查询
- **核心**：聚合函数（COUNT/SUM/AVG/MIN/MAX）、GROUP BY、HAVING、聚合 FILTER 子句、数组聚合、布尔聚合
- **代码**：聚合分组脚本
- **重点**：掌握 `FILTER` 与数组聚合等特色聚合

### 阶段三：高级查询

#### Day07 - 多表连接查询
- **核心**：INNER/LEFT/RIGHT/FULL JOIN、USING、自连接、交叉连接、LATERAL 子查询、UNION/EXCEPT/INTERSECT
- **代码**：多表连接脚本
- **重点**：掌握 LATERAL 求列相关子查询

#### Day08 - 子查询与 CTE
- **核心**：标量子查询、行子查询、IN/EXISTS、Common Table Expression（WITH）、递归 CTE、WITH RECURSIVE
- **代码**：子查询与 CTE 脚本
- **重点**：掌握递归 CTE 解决层级/树形查询

#### Day09 - 函数与窗口函数
- **核心**：常用字符串/日期/数值函数、窗口函数（ROW_NUMBER/RANK/DENSE_RANK/LAG/LEAD/NTILE）、OVER PARTITION BY、聚合窗口
- **代码**：函数与窗口脚本
- **重点**：掌握窗口函数的应用与逻辑

### 阶段四：性能与并发

#### Day10 - 索引与执行计划
- **核心**：B-tree 主键/唯一/表达式/部分索引、GIN/GiST/BRIN、EXPLAIN ANALYZE 解读、覆盖索引、索引使用场景
- **代码**：索引与 EXPLAIN 脚本
- **重点**：读懂执行计划、按场景选索引类型

#### Day11 - 事务、锁与 MVCC
- **核心**：事务 ACID、BEGIN/COMMIT/ROLLBACK、隔离级别、行级锁（FOR UPDATE/SKIP LOCKED）、MVCC 快照、死锁
- **代码**：事务与锁脚本
- **重点**：理解 MVCC 与隔离级别如何保证并发正确性

### 阶段五：工程与生产

#### Day12 - 视图、存储过程与函数
- **核心**：普通视图、物化视图（REFRESH）、SQL 函数、触发器、PL/pgSQL 函数、SECURITY DEFINER
- **代码**：视图与函数脚本
- **重点**：掌握物化视图与 PL/pgSQL 编程

#### Day13 - 权限、备份与恢复
- **核心**：角色/用户、GRANT/REVOKE、行级安全（RLS）、备份 pg_dump/pg_dumpall、恢复 psql/pg_restore、Python 连接 psycopg2
- **代码**：权限脚本 + Python 连接示例
- **重点**：掌握备份恢复与最小权限原则

#### Day14 - 数据库设计、JSON 与性能优化
- **核心**：数据库设计范式、JSONB 高效查询与索引（GIN）、全文检索（tsvector/to_tsvector）、性能调优清单
- **代码**：JSON/全文检索/设计脚本
- **重点**：掌握 pgvector 思路与 AI 应用落地

---

## 目录结构

```
PostgreSQL/
├── README.md                    # 本板块总纲
├── Day01 - PostgreSQL简介与环境安装/
│   ├── README.md                # 当天学习文档
│   └── Code/
│       ├── 00-environment-check.sql
│       └── ...(示例 SQL)
├── Day02 - DDL与Schema模式/
│   └── ...
└── Day14 - 数据库设计JSON与性能优化/
    └── ...
```

每个 `DayXX` 目录包含 **README.md**（当天知识讲解）与 **Code/**（可直接执行的 SQL 脚本 / Python 示例）。

---

## 学习建议

1. **边学边练**：PostgreSQL 是实践型技能，每学一个语法立刻运行脚本验证。
2. **用好 psql**：掌握 `psql` 命令行（`\l`、`\dt`、`\d table`、`\x`），效率远高图形工具。
3. **重视执行计划**：Day10 的 EXPLAIN 是性能调优的核心，反复练习解读。
4. **对比 MySQL**：若学过 MySQL 模块，重点对比二者在类型、索引、特性上的差异。
5. **对接 AI**：Day14 结合 JSONB 与向量检索思路，理解 PostgreSQL 在 RAG 中的角色。

---

## 如何运行代码

本板块的 `Code/` 目录包含两类文件：

- **SQL 脚本（.sql）**：直接用 psql 执行：

  ```bash
  # 连接指定数据库并执行
  psql -h localhost -U postgres -d mydb -f 00-environment-check.sql

  # 或在 psql 交互内
  \i d:/Coding/AI-FullStack/PostgreSQL/Day01*/Code/00-environment-check.sql
  ```

- **Python 示例（.py）**：用于连接与操作演示（需安装 psycopg2）：

  ```bash
  pip install psycopg2-binary
  python connect_demo.py
  ```

每个 Day 的 README.md 都标注了正确的执行方式与前置条件。

---

## 知识点速查

| 主题 | 一句话速记 |
|------|-----------|
| Schema | 数据库内命名空间，`库.schema.表` 三层结构 |
| JSONB | 二进制 JSON 类型，配合 `@>`/`GIN` 高效查询半结构化数据 |
| 数组 | PostgreSQL 原生支持数组类型 `int[]`、`text[]` |
| RETURNING | DML 后返回受影响行，免二次查询 |
| ON CONFLICT | 冲突时执行 UPSERT（就地更新或忽略） |
| CTE | `WITH ... AS` 临时结果集，`WITH RECURSIVE` 递归查询树形结构 |
| 窗口函数 | `OVER (PARTITION BY ... ORDER BY ...)` 不合并行做排行/累计 |
| 索引 | B-tree 通用、GIN 数组/JSON、GiST 全文/BIT、BRIN 大表范围 |
| EXPLAIN | 查看执行计划，`ANALYZE` 实际执行与耗时 |
| MVCC | 多版本并发控制，读写互不阻塞 |
| 物化视图 | 将查询结果物化存储，`REFRESH` 手动/定时刷新 |
| pg_dump | 逻辑备份工具，恢复用 psql / pg_restore |
| RLS | 行级安全，按当前用户限制可见行 |
| pgvector | 扩展使 PG 支持向量存储与相似度检索（RAG） |

---

## 后续板块

完成 PostgreSQL 后，可继续深入学习：

- **Redis**：内存缓存、会话、排行榜，与 PostgreSQL 组成「缓存 + 持久化」组合
- **VectorDB**：向量数据库专项，对比 pgvector 与专用向量库
- **NestJS / Prisma**：用 ORM 以类型安全方式访问 PostgreSQL
- **Docker**：用容器化方式搭建 PostgreSQL 开发环境

各板块相互独立、顺序可调，可按需要跳读。