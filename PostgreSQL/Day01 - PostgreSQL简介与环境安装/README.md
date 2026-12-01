# Day01 - PostgreSQL 简介与环境安装

> 本章节认识 PostgreSQL 的定位与核心特性，理解它与 MySQL 的差异，安装并配置环境，掌握 psql 命令行与首个连接，为后续 13 天奠定基础。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 PostgreSQL 是什么](#21-postgresql-是什么)
  - [2.2 核心特性](#22-核心特性)
  - [2.3 vs MySQL](#23-vs-mysql)
  - [2.4 体系架构](#24-体系架构)
  - [2.5 对 AI 全栈的意义](#25-对-ai-全栈的意义)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 库 / Schema / 表三层结构](#31-库--schema--表三层结构)
  - [3.2 psql 常用命令](#32-psql-常用命令)
  - [3.3 连接方式](#33-连接方式)
  - [3.4 配置文件](#34-配置文件)
- [四、环境搭建步骤](#四环境搭建步骤)
- [五、关键知识点总结](#五关键知识点总结)
- [六、实战练习](#六实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **准确描述 PostgreSQL 本质**：理解它是功能最全面、最接近 SQL 标准的开源关系型数据库。
2. **说出核心特性**：JSONB、数组、CTE、窗口函数、物化视图、MVCC 等。
3. **对比 MySQL**：能从类型/特性/适用场景维度说清差异。
4. **完成环境安装**：安装 PostgreSQL 14+，验证连接成功。
5. **熟练使用 psql**：掌握查看库、表、连接等基本命令。

---

## 二、理论知识

### 2.1 PostgreSQL 是什么

PostgreSQL（简称 **Postgres** / **PG**）是一个**功能强大的开源对象-关系型数据库管理系统**（ORDBMS）。由 PostgreSQL Global Development Group 维护，以其**标准合规性、可扩展性、可靠性**著称，被广泛用于生产环境。

核心定位：

- **关系型**：以表、行、列组织数据，支持 SQL 标准。
- **对象-关系**：在关系模型之上，支持自定义类型、继承、函数等面向对象能力。
- **最先进**：长期被认为是最接近 SQL 规范、功能最完整的开源数据库。

自 1996 年发布以来持续演进，最新版本（17/18）在性能、并发、扩展上不断强化。

### 2.2 核心特性

1. **丰富的数据类型**：原生支持数组、JSON/JSONB、UUID、枚举、范围、网络地址、几何等。
2. **强大的查询能力**：CTE（含递归）、窗口函数、`FILTER` 聚合、`DISTINCT ON`、`LATERAL` 等。
3. **多版本并发控制 MVCC**：读写互不阻塞，高并发下表现优异。
4. **索引丰富**：B-tree、GIN、GiST、SP-GiST、BRIN，满足各类查询。
5. **可扩展性**：`CREATE EXTENSION` 安装扩展，如 `pgvector`（向量检索引力）、PostGIS（地理信息）。
6. **安全与权限**：细粒度角色权限、行级安全（RLS）、SSL。
7. **可靠性**：WAL 预写日志、崩溃恢复、在线备份、主从复制。

### 2.3 vs MySQL

| 维度 | PostgreSQL | MySQL |
| --- | --- | --- |
| 类型支持 | 数组/JSONB/UUID/枚举/范围等丰富 | 相对基础，JSON 功能较弱 |
| 高级查询 | CTE递归/窗口/物化视图/LATERAL | CTE/窗口较完善但物化视图弱 |
| MVCC | 内置，读写多版本 | InnoDB 有，机制不同 |
| 索引 | B-tree/GIN/GiST/BRIN 丰富 | B-tree/hash/FULLTEXT |
| 扩展 | 超级丰富（pgvector/PostGIS） | 较少 |
| 许可 | PostgreSQL License（宽松） | GPL |
| 擅长 | 复杂查询、数据完整性、地理/向量 | 简单读写、Web 高并发读 |
| 学习曲线 | 较陡 | 较平缓 |

**选型**：复杂查询、数据完整性要求高、需要向量/地理扩展 → **PostgreSQL**；追求极致简单、超大并发简单读 → MySQL 也可。

### 2.4 体系架构

PostgreSQL 采用**多进程 + 共享内存**架构（区别于 MySQL 的多线程）：

```
┌─────────────────────────────────────────────┐
│            客户端（psql / 应用）             │
└──────────────────┬──────────────────────────┘
                   │ 网络连接
┌──────────────────▼──────────────────────────┐
│          PostgreSQL 服务端                   │
│  ┌───────────────────────────────────────┐  │
│  │ postmaster（主进程/监听）              │  │
│  │        │                              │  │
│  │  ┌───▼───┐  ┌────┐  ┌────┐          │  │
│  │  │backend│  │backend││backend│ ...    │  │  ← 每连接一个进程
│  │  └───────┘  └────┘  └────┘          │  │
│  │        共享缓冲区 Shared Buffers      │  │
│  │        WAL（预写日志）                │  │
│  │        background：checkpoint等进程   │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

- **每个客户端连接对应一个后端进程（backend process）**，进程间通过共享内存通信。
- **WAL（Write-Ahead Logging）**：先写日志再写数据，保证崩溃时可恢复。
- 客户端与应用库（psycopg2、pg）通过网络（默认 5432 端口）连接。

### 2.5 对 AI 全栈的意义

对 AI 全栈工程师，PostgreSQL 是数据层的强健底座：

1. **向量检索（RAG）**：安装 `pgvector` 即可在 PG 中存储向量嵌入并做近邻检索，与专用向量库同思路（更集中建型）。
2. **结构化业务数据**：用户、会话、配置、日志等用关系表可靠存储。
3. **半结构化/非结构化元数据**：用 JSONB 灵活存储大模型产出的 JSON。
4. **与后端框架协作**：NestJS（TypeORM）、Next.js（Prisma）、Python（SQLAlchemy）都原生支持 PostgreSQL。
5. **数据完整性保障**：外键、约束、事务确保 AI 应用的数据线程可靠。

---

## 三、核心概念解析

### 3.1 库 / Schema / 表三层结构

PostgreSQL 分层为 **数据库 → Schema → 表**（比 MySQL 多一层 Schema）：

```
PostgreSQL 集群
└── 数据库 database_a
    ├── Schema public       # 默认 schema
    │   └── 表 users
    │   └── 表 orders
    └── Schema analytics    # 自定义 schema
        └── 表 daily_stats

完整引用：database_a.public.users
```

- **默认 Schema 是 `public`**，直接用 `users` 即 `public.users`。
- Schema 用于逻辑分模块（如按业务域划分），多 Schema 互不冲突。
- 一条完整的表名可写 `database.schema.table`（跨库查询较受限，通常只在一库内用 schema）。

### 3.2 psql 常用命令

psql 是 PostgreSQL 的命令行客户端，`\` 开头的为元命令：

| 命令 | 作用 |
| --- | --- |
| `\l` | 列出所有数据库 |
| `\dt` | 列出当前库的表 |
| `\d 表名` | 查看表结构 |
| `\dn` | 列出 Schema |
| `\du` | 列出角色/用户 |
| `\c 库名` | 切换数据库 |
| `\x` | 切换竖排显示（结果宽时好用） |
| `\q` | 退出 psql |
| `\i 文件` | 执行 SQL 文件 |
| `\?` | 帮助 |

### 3.3 连接方式

**命令行连接**：

```bash
psql -h localhost -p 5432 -U postgres -d postgres
psql -U postgres   # 默认用户 postgres、库 postgres
```

连接后会出现 `postgres=#` 提示符（`#` 表示超级用户，`>` 表示普通用户）。

**应用连接（Python 示例，Day13 深入）**：

```python
import psycopg2

conn = psycopg2.connect(
    host="localhost", port=5432, dbname="mydb",
    user="postgres", password="yourpass"
)
```

### 3.4 配置文件

PostgreSQL 的数据目录（通常 `C:\Program Files\PostgreSQL\17\data\`）下有几个关键配置：

- **postgresql.conf**：端口（listen_addresses、port 5432）、内存（shared_buffers）、WAL 等核心参数。
- **pg_hba.conf**：客户端访问认证规则（哪种用户/IP 允许哪种认证方式）。
- **pg_ident.conf**：操作系统用户与数据库用户的映射。

修改 `port`、`shared_buffers` 等常用参数后需重启服务，改 `pg_hba.conf` 常需 reload。

---

## 四、环境搭建步骤

以下以 Windows 为例（macOS/Linux 用对应安装器或包管理器）。

### 4.1 安装 PostgreSQL

1. 前往 [postgresql.org/download](https://www.postgresql.org/download/) 选择对应平台。
2. Windows 下载 **EDB 安装器**，双击安装。
3. 安装向导中：选择组件（通常勾选 PostgreSQL Server、pgAdmin 4、Command Line Tools），设置 **超级用户 postgres 的密码**，端口用默认 **5432**。
4. 完成后服务自动启动。

### 4.2 验证安装（运行附带检测脚本）

本 Day 的 `Code/00-environment-check.sql` 会查看版本、当前用户、schema 等：

```bash
psql -U postgres -d postgres -f "Day01 - PostgreSQL简介与环境安装/Code/00-environment-check.sql"
```

也可在 psql 内：
```sql
\i "Day01 - PostgreSQL简介与环境安装/Code/00-environment-check.sql"
```

### 4.3 基础验证命令

```sql
SELECT version();               -- 查看版本
SELECT current_user;            -- 当前用户
SELECT current_database;        -- 当前数据库
\conninfo                        -- 连接信息（psql 元命令）
```

### 4.4 配置 IDE（可选）

- **pgAdmin 4**：图形界面，随安装器附带，适合可视化操作。
- **DBeaver**：通用数据库客户端，界面友好，跨平台。
- **VS Code + SQLTools 扩展**：编辑器中运行 SQL。

---

## 五、关键知识点总结

- **PostgreSQL** 是功能最全、最贴近 SQL 标准的开源关系型数据库（ORDBMS）。
- **核心特性**：JSONB、数组、CTE 递归、窗口函数、物化视图、MVCC、丰富索引、扩展能力强。
- **多一层 Schema**：库 → Schema → 表，默认 Schema 为 `public`。
- **多进程架构**：每连接一后端进程 + 共享内存 + WAL。
- **psql 元命令**：`\l`、`\dt`、`\d`、`\c`、`\i`、`\x`、`\q`。
- **端口 5432**、超级用户 `postgres`。
- **对 AI 的价值**：pgvector 向量检索、JSONB 半结构数据、与后端框架无缝协作。

---

## 六、实战练习

### 练习一：00-environment-check.sql —— 环境检查

**任务描述**：在 psql 中执行环境检查脚本，确认版本、用户、schema 与数据库列表，完成一次到 PostgreSQL 的连接。

**运行方式**

```bash
psql -U postgres -d postgres -f "Day01 - PostgreSQL简介与环境安装/Code/00-environment-check.sql"
```

### 练习二：01-hello-sql.sql —— 首次查询体验

**任务描述**：执行 hello-sql 脚本，理解 SELECT 基本语法、当前库/用户、算术求值等。

**运行方式**

```bash
psql -U postgres -d postgres -f "Day01 - PostgreSQL简介与环境安装/Code/01-hello-sql.sql"
```

### 练习三：psql 命令练习

用 psql 交互运行 `\l`、`\dn`、`\du`、`\dt`，观察并记录输出，理解「库 → Schema → 表 → 角色」的全景。

---

## 下节预告

下一节 **Day02** 将进入 **DDL 与 Schema 模式**：深入 CREATE DATABASE / SCHEMA / TABLE，掌握约束体系、ALTER/DROP 与表的生命周期管理。