# Day04 - DML 数据增删改

> 本章节掌握 PostgreSQL 的数据操作能力。重点掌握 `INSERT`（多行、`ON CONFLICT` UPSERT）、`UPDATE`、`DELETE`，以及 `RETURNING` 与 COPY 批量导入等特色能力。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 INSERT 插入](#21-insert-插入)
  - [2.2 多行插入与 INSERT INTO SELECT](#22-多行插入与-insert-into-select)
  - [2.3 ON CONFLICT UPSERT](#23-on-conflict-upsert)
  - [2.4 UPDATE 更新](#24-update-更新)
  - [2.5 DELETE 删除](#25-delete-删除)
  - [2.6 RETURNING 返回](#26-returning-返回)
  - [2.7 COPY 批量导入导出](#27-copy-批量导入导出)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 UPSERT 的冲突判定](#31-upsert-的冲突判定)
  - [3.2 UPDATE 防误操作](#32-update-防误操作)
  - [3.3 RETURNING 的用途](#33-returning-的用途)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **掌握 INSERT 各种形式**：单行、多行、SELECT 结果插入。
2. **使用 ON CONFLICT**：实现 UPSERT（冲突时更新或忽略）。
3. **UPDATE / DELETE**：条件更新删除，理解 WHERE 的重要性。
4. **使用 RETURNING**：DML 后直接返回受影响行。
5. **COPY 批量导入**：从文件/结果集快速导数据。

---

## 二、理论知识

### 2.1 INSERT 插入

```sql
INSERT INTO students (name, email, age)
VALUES ('张三', 'zhangsan@example.com', 20);
```

省略列名则需按表列顺序给全部值（不推荐，易错）。可使用 `DEFAULT`：

```sql
INSERT INTO students (name, email, age, active)
VALUES ('李四', 'lisi@example.com', 21, DEFAULT);   -- active 用默认 true
```

### 2.2 多行插入与 INSERT INTO SELECT

**多行**：

```sql
INSERT INTO students (name, email, age) VALUES
  ('王五', 'wangwu@example.com', 22),
  ('赵六', 'zhaoliu@example.com', 23),
  ('钱七', 'qianqi@example.com', 24);
```

**从查询插入**：

```sql
INSERT INTO archive_students (name, email)
SELECT name, email FROM students WHERE active = FALSE;
```

### 2.3 ON CONFLICT UPSERT

**UPSERT**（UPdate + inSERT）是配 `ON CONFLICT` 的 INSERT，冲突（违反唯一约束/主键）时执行更新而非报错：

```sql
-- 冲突时更新 email
INSERT INTO students (id, name, email) VALUES (1, '张三', 'new@example.com')
ON CONFLICT (id) DO UPDATE SET
  email = EXCLUDED.email;

-- 冲突时忽略（什么都不做）
INSERT INTO students (id, name, email) VALUES (1, '张三', 'x@example.com')
ON CONFLICT (id) DO NOTHING;
```

关键点：
- `ON CONFLICT (id)` 指定判断冲突的列（需有唯一约束/主键）。
- `EXCLUDED` 表示本次准备插入的值，用来在更新中引用。
- `DO NOTHING`：冲突则跳过该行。

综合例子（更新但保留旧的 name）：

```sql
INSERT INTO students (id, name, email) VALUES (1, '新名', 'z@example.com')
ON CONFLICT (id) DO UPDATE SET
  email  = EXCLUDED.email,        -- 用新 email
  name   = students.name;         -- 保留旧 name
```

### 2.4 UPDATE 更新

```sql
UPDATE students
SET age = age + 1
WHERE id = 3;

UPDATE students
SET name = '新名', email = 'e@example.com'
WHERE email = 'zhangsan@example.com';
```

注意：
- **强烈建议带 WHERE**！缺 WHERE 会更新全表。
- 可用其它表驱动更新（`FROM` + `WHERE` 联动）：

```sql
UPDATE students s
SET active = FALSE
FROM enrollments e
WHERE s.id = e.student_id AND e.grade IS NULL;
```

### 2.5 DELETE 删除

```sql
DELETE FROM students WHERE id = 10;        -- 按主键删
DELETE FROM students;                      -- 清空全表（慎用！）
TRUNCATE TABLE students;                  -- 更快地清空（不可回滚到逐行层面，但可回滚事务）
```

区别：
- `DELETE`：逐行删除，可带 WHERE，触发触发器，慢。
- `TRUNCATE`：一次性清空整表，快，不能带 WHERE。二者都可被事务回滚（TRUNCATE 也支持事务回滚）。

### 2.6 RETURNING 返回

**`RETURNING`** 是 PostgreSQL 特色：DML 后直接返回受影响行的指定列/整行，避免二次查询：

```sql
-- INSERT 返回 id（尤其配合 IDENTITY）
INSERT INTO students (name, email) VALUES ('周八', 'zhou@example.com')
RETURNING id, name, created_at;

-- UPDATE 返回更新后的值
UPDATE students SET age = age + 1 WHERE id = 2
RETURNING id, name, age;

-- DELETE 返回被删行
DELETE FROM students WHERE id = 9
RETURNING id, name;
```

配合 `RETURNING *` 返回整行。常用于拿到生成的主键、或对更新后的数据进行日志/缓存。

### 2.7 COPY 批量导入导出

**`COPY`** 是 PostgreSQL 的高性能批量导入/导出（比逐行 INSERT 快很多）：

```sql
-- 从 CSV 文件导入到表
COPY students (name, email, age)
FROM 'C:/tmp/students.csv'
WITH (FORMAT csv, HEADER true);

-- 导出查询结果到文件
COPY (SELECT id, name FROM students)
TO 'C:/tmp/out.csv'
WITH (FORMAT csv, HEADER true);

-- 在 psql 中用 psql 下的 \copy 可访问客户端文件（无需超级用户）
\copy students TO 'out.csv' WITH CSV HEADER
```

> `COPY`（服务端）需读取服务器上的文件；psql 的 `\copy` 读取客户端文件，更常用于开发。

---

## 三、核心概念解析

### 3.1 UPSERT 的冲突判定

- **冲突列**：`ON CONFLICT (col1, col2)` 列出有唯一约束/主键的列。
- `ON CONFLICT ON CONSTRAINT 名字`：按约束名指定。
- `EXCLUDED` 引用待插入行；`表别名.列` 引用已存在行。
- 无唯一约束的列不能作为冲突判定列。

### 3.2 UPDATE 防误操作

防止误更新全表的常用手段：
1. **始终写 WHERE**（用主键或明确条件）。
2. `UPDATE ... WHERE id = $1 AND active = true` 用复合条件减少误伤。
3. 关键策略：先 `SELECT` 模查目标再 `UPDATE`，确认影响行数。
4. 生产建 `BEFORE UPDATE` 触发器或权限限制。

### 3.3 RETURNING 的用途

- **取回自增主键**：INSERT 后拿 `id`。
- **确认变更结果**：UPDATE 后看新值。
- **审计/日志**：DELETE 返回被删行做记录。
- 在 `RETURNING` 里可用表达式、字段（如 `RETURNING name || email`）。

---

## 四、关键知识点总结

- **INSERT**：单行/多行/INSERT INTO SELECT 插入。
- **ON CONFLICT UPSERT**：`DO UPDATE`（更新）/ `DO NOTHING`（忽略），用 `EXCLUDED` 引用待插入值。
- **UPDATE**：带 WHERE，可用 FROM 联动其它表，缺 WHERE 会全表更新。
- **DELETE**：带 WHERE 可用，TRUNCATE 清空更快但无 WHERE。
- **RETURNING**：DML 后返回影响行，取主键/确认变更/审计。
- **COPY**：高性能批量导入导出，CSV 格式，`\copy` 用于客户端文件。
- **安全**：UPDATE/DELETE 始终 WHERE，先 SELECT 验证再执行。

---

## 五、实战练习

### 练习一：01-insert-upsert.sql —— 插入与 UPSERT

**任务描述**：练习单行/多行插入、`INSERT INTO SELECT`、`ON CONFLICT` 的 UPSERT 三种形态。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day04 - DML数据增删改/Code/01-insert-upsert.sql"
```

### 练习二：02-update-delete-returning.sql —— 更新删除与 RETURNING

**任务描述**：练习条件更新、联动更新、删除、以及 RETURNING 获取结果。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day04 - DML数据增删改/Code/02-update-delete-returning.sql"
```

### 练习三：COPY 导入导出

准备一个 CSV 文件，用 `\copy` 导入到临时表并导出，体验高性能批量操作。

---

## 下节预告

下一节 **Day05** 将进入 **DQL 查询与运算符**：掌握 SELECT 基础、WHERE 过滤、LIKE/ILIKE、排序、LIMIT/OFFSET、DISTINCT、CASE 表达式与类型转换。