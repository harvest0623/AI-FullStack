# Day03 - 数据类型与约束

> 本章节系统掌握 PostgreSQL 的类型系统。重点学习其「差异化优势」——数组、JSON/JSONB、UUID、枚举、范围类型，同时回顾数值/字符串/日期等基础类型与各类约束的实践运用。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 数值类型](#21-数值类型)
  - [2.2 字符串类型](#22-字符串类型)
  - [2.3 日期时间类型](#23-日期时间类型)
  - [2.4 布尔类型](#24-布尔类型)
  - [2.5 数组类型](#25-数组类型)
  - [2.6 JSON 与 JSONB](#26-json-与-jsonb)
  - [2.7 其它特色类型](#27-其它特色类型)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 类型选择建议](#31-类型选择建议)
  - [3.2 约束实战组合](#32-约束实战组合)
  - [3.3 类型转换 cast](#33-类型转换-cast)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **掌握基础类型**：数值、字符串、日期、布尔的正确用法。
2. **使用数组类型**：定义、插入、访问与常用数组函数。
3. **区分 JSON 与 JSONB**：理解二者差异与选型。
4. **使用特色类型**：UUID、枚举、范围、网络地址等。
5. **组合约束**：在真实表设计中熟练搭配各类约束。

---

## 二、理论知识

### 2.1 数值类型

| 类型 | 占用 | 说明 |
| --- | --- | --- |
| `SMALLINT` | 2B | -32768 ~ 32767 |
| `INTEGER`（int） | 4B | -21亿 ~ 21亿，最常用 |
| `BIGINT` | 8B | 超大整数 |
| `NUMERIC(p,s)` | 变长 | 精确小数（金额） |
| `REAL` / `DOUBLE PRECISION` | 4B/8B | 浮点（近似） |

```sql
SELECT
  1::numeric(10,2) AS money,
  10::numeric / 4 AS exact_div,     -- 2.5000…（精确）
  1::real / 3 AS approx_float;      -- 0.333…（近似）
```

**要点**：金额/精确计算用 `NUMERIC`；科学/统计近似可用浮点。整数除法需注意显式转成小数。

### 2.2 字符串类型

| 类型 | 说明 |
| --- | --- |
| `CHAR(n)` | 定长，不足补空格（少用） |
| `VARCHAR(n)` | 变长，限长度；`VARCHAR` 不限长度 |
| `TEXT` | 变长，无限长度，最常用 |

```sql
SELECT 'hello'::varchar(10) AS s,
       'it''s' AS escaped,         -- 单引号转义（双写）
       E'换行\n制表\t' AS special; -- E 前缀转义序列
```

**要点**：PostgreSQL 中 `VARCHAR(n)`、`TEXT` 性能差异很小，灵活文本常用 `TEXT`；字符串字面量用单引号（双引号是标识符）。

### 2.3 日期时间类型

| 类型 | 说明 |
| --- | --- |
| `DATE` | 日期，无时间 |
| `TIME` / `TIMETZ` | 时间（±时区） |
| `TIMESTAMP` | 时间戳，无时区 |
| `TIMESTAMPTZ` | 时间戳+时区（推荐） |
| `INTERVAL` | 时间间隔 |

```sql
SELECT
  now() AS now_ts,                         -- TIMESTAMPTZ
  CURRENT_DATE AS today,
  now() + INTERVAL '2 days' AS later,
  now() - INTERVAL '1 hour' AS earlier;
```

**要点**：业务时间戳统一用 `TIMESTAMPTZ`（存储 UTC，展示时按会话时区转换），避免时区混乱。

### 2.4 布尔类型

```sql
SELECT
  TRUE AS t,
  FALSE AS f,
  NULL::boolean AS n,                 -- 三值逻辑：TRUE/FALSE/NULL
  (age > 18) AS is_adult;             -- 一般来自表达式
```

PostgreSQL 用 `TRUE`/`FALSE` 字面量（也接受 `true/false`、`t/f`、`1/0`）。注意 SQL 的**三值逻辑**：`NULL` 参与比较结果为 `NULL`（非真非假），过滤时用 `IS NULL`。

### 2.5 数组类型

PostgreSQL 原生支持数组，是独特优势：

```sql
-- 建表
CREATE TABLE tags_demo (
  id INT PRIMARY KEY,
  tags TEXT[],                 -- 字符串数组
  scores INT[]                 -- 整数数组
);

-- 插入
INSERT INTO tags_demo VALUES
  (1, ARRAY['react', 'next'], ARRAY[90, 85]),
  (2, ARRAY['python', 'ai'], ARRAY[80, 95]);

-- 访问（下标从 1 开始！）
SELECT id, tags[1] AS first_tag FROM tags_demo;
```

常用数组函数：

```sql
SELECT
  array_length(tags, 1) AS len,          -- 长度
  cardinality(scores) AS n,              -- 元素个数
  'a' = ANY(tags) AS has_a,              -- 是否包含元素
  array_append(tags, 'new') AS appended, -- 追加
  unnest(tags) AS one_row_per_tag        -- 拆成行
FROM tags_demo WHERE id = 1;
```

### 2.6 JSON 与 JSONB

PostgreSQL 的 JSON 支持是其杀手锏之一：

| 类型 | 说明 |
| --- | --- |
| `JSON` | 文本存储，保留原格式/顺序、含重复键；每次解析慢 |
| `JSONB` | 二进制存储，去重、无顺序、索引高效；**推荐** |

```sql
CREATE TABLE docs (
  id INT PRIMARY KEY,
  payload JSONB NOT NULL
);

INSERT INTO docs VALUES
  (1, '{"name":"张三","age":28,"skills":["sql","python"]}'),
  (2, '{"name":"李四","age":35,"skills":["node","ai"],"active":true}');

-- 访问字段
SELECT payload->'name' AS name,           -- -> 返回 JSON
       payload->>'name' AS name_text,     -- ->> 返回 text
       payload->'skills'->>0 AS first_skill
FROM docs;
```

JSONB 查询运算符（Day14 深入索引）：

```sql
-- 包含判断
SELECT * FROM docs WHERE payload @> '{"active": true}';
-- 键存在
SELECT * FROM docs WHERE payload ? 'active';
```

**JSON vs JSONB 选型**：需要保留原始格式/键顺序、主要存原样 → `JSON`；需要查询、索引、去重 → `JSONB`。

### 2.7 其它特色类型

| 类型 | 说明 |
| --- | --- |
| `UUID` | 全局唯一标识，如 `gen_random_uuid()` |
| `ENUM`（`CREATE TYPE ... AS ENUM`） | 自定义枚举 |
| 范围类型（`tsrange`/`int4range`） | 表示区间，有专门操作符 |
| `INET`/`CIDR` | IP 地址 |
| `BYTEA` | 二进制大对象 |

```sql
-- 枚举
CREATE TYPE mood AS ENUM ('sad','ok','happy');
-- UUID
SELECT gen_random_uuid() AS uid;
-- 范围
SELECT '[2024-01-01, 2024-01-31)'::tsrange AS jan;
```

---

## 三、核心概念解析

### 3.1 类型选择建议

- **整数 ID**：`BIGINT` 或 `INT`，避免用字符串做主键。
- **金额**：`NUMERIC(p,s)` 精确。
- **日期时间**：`TIMESTAMPTZ`（推荐）。
- **灵活文本**：`TEXT`。
- **半结构化数据/JSON 输出**：`JSONB`。
- **全球唯一 / 跨系统 ID**：`UUID`。
- **标签多值**：数组 或 关联表（多对多用关联表更规范）。

### 3.2 约束实战组合

一张规范的业务表往往是「类型 + 约束」的组合：

```sql
CREATE TABLE accounts (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email       TEXT NOT NULL UNIQUE,
  status      TEXT NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending','active','disabled')),
  role        TEXT NOT NULL DEFAULT 'user',
  balance     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  tags        TEXT[] DEFAULT '{}'
);
```

约束要点回顾：主键唯一非空、CHECK 限枚举值、默认值、创建时间戳、数组默认空数组。

### 3.3 类型转换 cast

PostgreSQL 风格 `值::类型` 或标准 `CAST(值 AS 类型)`：

```sql
SELECT
  '123'::int + 1 AS n,           -- 文本→整型
  CAST('2024-01-01' AS date) AS d,
  123::text AS s,
  '42.5'::numeric::int AS i;     -- 连续转换
```

转换失败会抛错；用 `::` 比较简洁，需注意隐式转换未必总成功。

---

## 四、关键知识点总结

- **数值**：整数用 SMALLINT/INT/BIGINT，精确小数用 NUMERIC。
- **字符串**：TEXT 最常用，字面量用单引号，双引号是标识符。
- **日期**：业务用 TIMESTAMPTZ，INTERVAL 做时间运算。
- **布尔**：TRUE/FALSE/NULL 三值逻辑，NULL 比较需 IS NULL。
- **数组**：下标从 1 开始，ARRAY 构造、unnest 拆行、ANY 判包含。
- **JSON vs JSONB**：需查询/索引用 JSONB（推荐），保留原文用 JSON。
- **特色类型**：UUID、ENUM、范围、INET、BYTEA。
- **约束组合**：PK/UNIQUE/CHECK/DEFAULT 结合类型形成规范表。
- **转换**：`值::类型` 或 `CAST`。

---

## 五、实战练习

### 练习一：01-data-types.sql —— 类型大全

**任务描述**：运行脚本演示数值、字符串、日期、布尔、数组、JSON/JSONB 的读写与函数。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day03 - 数据类型与约束/Code/01-data-types.sql"
```

### 练习二：02-jsonb-array.sql —— JSONB 与数组实操

**任务描述**：创建含 JSONB 与数组字段的表，练习访问字段、数组函数、JSON 包含查询。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day03 - 数据类型与约束/Code/02-jsonb-array.sql"
```

### 练习三：综合建表

用 `UUID` 主键 + `GEN_RANDOM_UUID()` + 枚举状态 + 数组标签 + TIMESTAMPTZ，设计一张「AI 应用用户」表，覆盖本日全部要点。

---

## 下节预告

下一节 **Day04** 将进入 **DML 数据增删改**：掌握 INSERT（多行/ON CONFLICT UPSERT）、UPDATE、DELETE、`RETURNING` 子句与 COPY 批量导入——PostgreSQL 数据操作的两大特色利器。