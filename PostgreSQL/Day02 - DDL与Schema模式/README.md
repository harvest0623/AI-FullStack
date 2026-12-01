# Day02 - DDL 与 Schema 模式

> 本章节掌握 PostgreSQL 的「骨架层」能力。深入创建数据库、Schema 与表，理解三层结构，掌握列约束、表约束、约束命名与级联约束，以及 ALTER/DROP 的完整生命周期管理。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 三层结构与 Schema](#21-三层结构与-schema)
  - [2.2 创建数据库 CREATE DATABASE](#22-创建数据库-create-database)
  - [2.3 创建 Schema CREATE SCHEMA](#23-创建-schema-create-schema)
  - [2.4 创建表 CREATE TABLE](#24-创建表-create-table)
  - [2.5 列约束与表约束](#25-列约束与表约束)
  - [2.6 ALTER 修改表](#26-alter-修改表)
  - [2.7 DROP 删除与 IF EXISTS](#27-drop-删除与-if-exists)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 约束命名规范](#31-约束命名规范)
  - [3.2 级联行为 ON DELETE](#32-级联行为-on-delete)
  - [3.3 SERIAL 与 IDENTITY](#33-serial-与-identity)
  - [3.4 注释与扩展](#34-注释与扩展)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **理解三层结构**：熟练用「库.Schema.表」引用对象。
2. **创建数据库与 Schema**：掌握 CREATE DATABASE / SCHEMA 及参数。
3. **创建表**：定义列类型与列约束、表约束。
4. **理解约束体系**：NULL/NOT NULL/UNIQUE/CHECK/PRIMARY KEY/FOREIGN KEY。
5. **ALTER / DROP**：增删改列、约束，安全删除对象。

---

## 二、理论知识

### 2.1 三层结构与 Schema

PostgreSQL 中对象完整路径为 **`数据库.Schema.对象`**（跨库不可直接 join，Schema 才是一库内分层）：

```
mydb  (database)
 └── public (schema, 默认)
 │     ├── users
 │     └── orders
 └── analytics (schema)
       └── daily_stats
```

- 默认 Schema 为 **`public`**。
- 搜索路径 `search_path` 决定未限定的表名优先去哪找（默认 `"$user", public`）。
- Schema 常按业务域/团队/微服务拆分，实现逻辑隔离与权限控制。

### 2.2 创建数据库 CREATE DATABASE

```sql
CREATE DATABASE mydb;                    -- 最基本
CREATE DATABASE mydb WITH                -- 带参数
  OWNER = app_owner
  ENCODING = 'UTF8'
  LC_COLLATE = 'C'                       -- 排序规则（生产常用 C/UTF8）
  LC_CTYPE = 'C'
  TEMPLATE = template0;                 -- 干净模板

-- 查看数据库
\l
-- 切换数据库（psql 内）
\c mydb
```

> 注意：编码/排序在创建时定死，后期改很麻烦；生产通常选 `UTF8` + 合理 `LC_COLLATE`。

### 2.3 创建 Schema CREATE SCHEMA

```sql
-- 在当前库创建 schema
CREATE SCHEMA analytics;
CREATE SCHEMA IF NOT EXISTS reports AUTHORIZATION app_owner;

-- 查看
\dn
SELECT schema_name FROM information_schema.schemata;
```

在指定 schema 下建表：

```sql
CREATE TABLE analytics.daily_stats ( ... );  -- 显式指定 schema
CREATE TABLE reports.report_a ( ... );       -- 其它 schema
```

### 2.4 创建表 CREATE TABLE

```sql
CREATE TABLE students (
  id           SERIAL PRIMARY KEY,        -- 自增主键（见 3.3）
  name         VARCHAR(50)  NOT NULL,
  email        VARCHAR(120) UNIQUE,       -- 唯一约束
  age          INT CHECK (age BETWEEN 0 AND 150),   -- 检查约束
  active       BOOLEAN NOT NULL DEFAULT TRUE,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ
);
```

列定义结构：`列名 类型 [约束...]`。
约束可写在列内（列约束）或表级别（表约束，可跨列）。

### 2.5 列约束与表约束

**列约束（单列）**：

| 约束 | 说明 |
| --- | --- |
| `NOT NULL` | 不允许为空 |
| `UNIQUE` | 值唯一 |
| `PRIMARY KEY` | 主键（隐含 NOT NULL + UNIQUE） |
| `CHECK (条件)` | 检查条件必须为真 |
| `DEFAULT 值` | 默认值 |
| `REFERENCES` | 外键引用另一表 |

**表约束（可跨列、可命名）**：

```sql
CREATE TABLE enrollments (
  student_id INT NOT NULL,
  course_id  INT NOT NULL,
  grade      NUMERIC(3,2),
  CONSTRAINT pk_enroll PRIMARY KEY (student_id, course_id),  -- 复合主键
  CONSTRAINT fk_enroll_student FOREIGN KEY (student_id)
      REFERENCES students(id) ON DELETE CASCADE,             -- 外键级联
  CONSTRAINT ck_grade CHECK (grade >= 0 AND grade <= 4.0)
);
```

关键点：
- **复合主键**：多个列共同作为主键，用表约束实现。
- **外键**保证引用完整性，配合 `ON DELETE` 决定子行处理。
- **CHECK** 用表约束可引用多列。

### 2.6 ALTER 修改表

**修改列**：

```sql
ALTER TABLE students ADD COLUMN phone VARCHAR(20);       -- 加列
ALTER TABLE students DROP COLUMN phone;                  -- 删列
ALTER TABLE students ALTER COLUMN age SET DEFAULT 18;    -- 改默认
ALTER TABLE students ALTER COLUMN age SET NOT NULL;      -- 设非空
ALTER TABLE students RENAME COLUMN name TO full_name;    -- 改列名
```

**修改约束 / 重命名表**：

```sql
ALTER TABLE students ADD CONSTRAINT uq_email UNIQUE (email);
ALTER TABLE students DROP CONSTRAINT uq_email;
ALTER TABLE students RENAME TO learner;   -- 重命名表
ALTER TABLE students SET SCHEMA archive;  -- 移动到其它 schema
```

> 大表加列默认带默认值会重写表（PG11+ 有优化），生产大表操作需评估锁与耗时。

### 2.7 DROP 删除与 IF EXISTS

```sql
DROP TABLE students;               -- 删除表
DROP TABLE IF EXISTS students;     -- 存在才删（避免报错）
DROP SCHEMA analytics CASCADE;     -- 级联删除 schema 及其内对象
DROP DATABASE mydb;                -- 删除库（需无活动连接）
```

- **CASCADE**：连带删除依赖它的对象（外键引用的子表等）。
- 默认是 `RESTRICT`：存在依赖时报错，防止误删。
- 删除库前确保没有其它连接在用它。

---

## 三、核心概念解析

### 3.1 约束命名规范

PostgreSQL 允许显式命名约束（推荐，便于维护与明确错误）：

```sql
CONSTRAINT pk_students PRIMARY KEY (id)        -- 主键
CONSTRAINT uq_students_email UNIQUE (email)    -- 唯一
CONSTRAINT fk_enroll_student FOREIGN KEY ...   -- 外键
CONSTRAINT ck_students_age CHECK (age > 0)     -- 检查
```

约定命名前缀：`pk_`（主键）、`uq_`（唯一）、`fk_`（外键）、`ck_`（检查）、`df_`（默认）。

### 3.2 级联行为 ON DELETE

外键的 `ON DELETE`/`ON UPDATE` 决定父行删除/更新时子行的处理：

| 行为 | 说明 |
| --- | --- |
| `CASCADE` | 子行一并删除 |
| `SET NULL` | 子外键置 NULL（列需可空） |
| `SET DEFAULT` | 子外键置默认值 |
| `RESTRICT` | 阻止删除（有引用则报错） |
| `NO ACTION` | 同 RESTRICT，但可延迟检查 |

```sql
FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
```

> `CASCADE` 方便但需谨慎：可能级联删除大量数据。默认 `NO ACTION` 最安全。

### 3.3 SERIAL 与 IDENTITY

PostgreSQL 有两种自增主键：

**方式一：SERIAL（历史风格）**

```sql
CREATE TABLE a (id SERIAL PRIMARY KEY, ...);
```

`SERIAL` 是「INT + 隐式序列」，会生成一个 background 序列对象。

**方式二：GENERATED IDENTITY（标准，推荐 PG10+）**

```sql
CREATE TABLE b (
  id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ...
);
```

- `GENERATED ALWAYS`：禁止手动插入该列（只能自动）。
- `GENERATED BY DEFAULT`：允许手动插入指定值。

**推荐**用 `GENERATED ALWAYS AS IDENTITY`（更符合 SQL 标准、更安全）。

### 3.4 注释与扩展

```sql
-- 表和列的注释
COMMENT ON TABLE students IS '学生信息表';
COMMENT ON COLUMN students.email IS '登录邮箱';

-- 安装扩展（如模糊匹配、向量）
CREATE EXTENSION IF NOT EXISTS pg_trgm;
```

注释随 `\d` 一起显示，便于团队维护；扩展是 PostgreSQL 强大之处（Day14 深入 pgvector 思路）。

---

## 四、关键知识点总结

- **三层结构**：数据库 → Schema → 表，默认 Schema=`public`。
- **CREATE DATABASE**：编码/排序创建时定，生产用 UTF8。
- **CREATE SCHEMA**：逻辑分模块，可 `CREATE SCHEMA x AUTHORIZATION y`。
- **列约束 vs 表约束**：单列用列级，跨列/复合用表级。
- **约束体系**：NOT NULL / UNIQUE / CHECK / PRIMARY KEY / FOREIGN KEY。
- **级联 ON DELETE**：CASCADE / SET NULL / RESTRICT 等，默认最安全。
- **ALTER**：加列、删列、改默认、加约束、重命名。
- **DROP + CASCADE**：删除对象及依赖，`IF EXISTS` 防报错。
- **IDENTITY**：推荐 `GENERATED ALWAYS AS IDENTITY` 而非 SERIAL。
- **命名规范**：`pk_`/`uq_`/`fk_`/`ck_` 前缀。

---

## 五、实战练习

### 练习一：01-create-db-schema.sql —— 建库建 Schema

**任务描述**：创建测试库 `mydb`、Schema `analytics` 与 `reports`，并查看它们。

**运行方式**

```bash
psql -U postgres -d postgres -f "Day02 - DDL与Schema模式/Code/01-create-db-schema.sql"
```

> 提示：练习中建库需超级用户权限；后续练习建议在 `mydb` 中操作。

### 练习二：02-create-tables.sql —— 建表与约束

**任务描述**：创建 `students`、`courses`、`enrollments` 三表，涵盖主键、唯一、检查、外键级联、IDENTITY 自增。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day02 - DDL与Schema模式/Code/02-create-tables.sql"
```

### 练习三：03-alter-drop.sql —— 表结构变更

**任务描述**：用 ALTER 加列、改默认、加约束，用 DROP IF EXISTS 安全删除，练习完整生命周期。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day02 - DDL与Schema模式/Code/03-alter-drop.sql"
```

---

## 下节预告

下一节 **Day03** 将进入 **数据类型与约束**：深入数值/字符串/日期类型，重点掌握 PostgreSQL 独特的数组、JSON/JSONB、UUID、枚举与范围类型，并系统回顾各类约束的用法。