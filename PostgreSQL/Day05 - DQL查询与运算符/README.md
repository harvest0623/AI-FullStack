# Day05 - DQL 查询与运算符

> 本章节掌握 PostgreSQL 的数据查询基础。掌握 `SELECT` 语法、`WHERE` 过滤、`LIKE`/`ILIKE` 模糊匹配、排序、`LIMIT/OFFSET`、去重、`CASE` 表达式与类型转换，为复杂查询打基础。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 SELECT 基础](#21-select-基础)
  - [2.2 WHERE 过滤与运算符](#22-where-过滤与运算符)
  - [2.3 LIKE 与 ILIKE](#23-like-与-ilike)
  - [2.4 排序 ORDER BY](#24-排序-order-by)
  - [2.5 分页 LIMIT / OFFSET](#25-分页-limit--offset)
  - [2.6 DISTINCT 去重](#26-distinct-去重)
  - [2.7 CASE 表达式](#27-case-表达式)
  - [2.8 NULL 处理](#28-null-处理)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 运算符优先级](#31-运算符优先级)
  - [3.2 文本连接与 ||](#32-文本连接与-)
  - [3.3 IS DISTINCT FROM](#33-is-distinct-from)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **编写基础 SELECT**：投影列、别名、字面量。
2. **使用 WHERE 过滤**：比较、逻辑、范围、IN。
3. **模糊匹配 LIKE/ILIKE**：区分大小写行为与通配符。
4. **排序与分页**：ORDER BY 多列、LIMIT/OFFSET。
5. **去重 DISTINCT 与 CASE**：处理唯一性与分支逻辑。
6. **处理 NULL**：COALESCE/NULLIF 等安全函数。

---

## 二、理论知识

### 2.1 SELECT 基础

```sql
-- 投影指定列 + 别名
SELECT name AS 姓名, email FROM students;

-- 整表
SELECT * FROM students;   -- 开发用，生产尽量避免 *（列出明确列更好）

-- 计算/字面量列
SELECT name, price * stock AS 库存总价值 FROM products;
```

别名用 `AS` 或直接空格；中文别名可用（生产建议英文）。

### 2.2 WHERE 过滤与运算符

```sql
-- 比较
SELECT * FROM products WHERE price >= 100;
SELECT * FROM products WHERE stock != 0;

-- 逻辑
SELECT * FROM products WHERE price > 100 AND stock > 0;
SELECT * FROM products WHERE price > 500 OR stock = 0;

-- 范围
SELECT * FROM products WHERE price BETWEEN 100 AND 1000;
SELECT * FROM products WHERE stock IN (0, 10, 50);

-- 排除
SELECT * FROM products WHERE stock NOT IN (0, 10);
```

运算符：`=  <>  <  <=  >  >=`，逻辑 `AND/OR/NOT`，范围 `BETWEEN/IN`。

### 2.3 LIKE 与 ILIKE

- **`LIKE`**：区分大小写（默认）。
- **`ILIKE`**：不区分大小写（PostgreSQL 特色）。
- 通配符：`%`（任意多字符）、`_`（单个字符）。

```sql
SELECT * FROM students WHERE name LIKE '张%';   -- 张开头（区分大小写仅对英文有意义）
SELECT * FROM students WHERE email LIKE '%example.com';
SELECT * FROM students WHERE name ILIKE '%AI%'; -- 不区分大小写包含 ai

-- 需要匹配字面 % 或 _ 用 ESCAPE
SELECT * FROM products WHERE name LIKE '100\%' ESCAPE '\';
```

### 2.4 排序 ORDER BY

```sql
-- 单列
SELECT * FROM products ORDER BY price;

-- 倒序
SELECT * FROM products ORDER BY price DESC;

-- 多列（先价格升序，同价格按库存降序）
SELECT * FROM products ORDER BY price ASC, stock DESC;

-- 按 NULL 位置控制
SELECT * FROM products ORDER BY price ASC NULLS LAST;
```

默认 NULL 在升序时排最后、倒序排最前，可用 `NULLS FIRST/LAST` 显式控制。

### 2.5 分页 LIMIT / OFFSET

```sql
SELECT * FROM products ORDER BY id LIMIT 10;        -- 前 10 条
SELECT * FROM products ORDER BY id LIMIT 10 OFFSET 20;  -- 跳过 20 条取 10 条
```

> 大表分页性能：`OFFSET` 会扫描跳过的行，数据量大时可用「游标/keyset 分页」（按上一页最后 id 过滤），效率更高。

### 2.6 DISTINCT 去重

```sql
SELECT DISTINCT city FROM users;
SELECT DISTINCT ON (city) * FROM users ORDER BY city, created_at DESC;  -- 每 city 取一条
```

**`DISTINCT ON (col)`** 是 PostgreSQL 特色：按 col 分组，取每组第一行（常配合 ORDER BY 选取最优）。

### 2.7 CASE 表达式

```sql
SELECT name,
       price,
       CASE
         WHEN price < 100  THEN '便宜'
         WHEN price < 500  THEN '中等'
         WHEN price < 1000 THEN '较贵'
         ELSE '昂贵'
       END AS grade
FROM products;
```

另一种简洁写法（等值判断）：

```sql
SELECT name,
       CASE status WHEN 'active' THEN '启用'
                   WHEN 'pending' THEN '待审'
                   ELSE '其它' END
FROM users;
```

### 2.8 NULL 处理

SQL 三值逻辑下，`NULL` 参与运算结果为 `NULL`。常用处理函数：

```sql
SELECT
  COALESCE(email, '无邮箱') AS email,      -- 取第一个非 NULL
  NULLIF(a, 0) AS no_zero,                 -- a=0 返回 NULL，避免除零错误
  NULLIF(age, 0) IS NULL AS age_is_null;
```

- `COALESCE(a, b, c)`：返回第一个非 NULL 参数。
- `NULLIF(x, y)`：若二者相等返回 NULL，否则返回 x（常用于防除零）。

---

## 三、核心概念解析

### 3.1 运算符优先级

SQL 中 `NOT` > `AND` > `OR`（AND 优先于 OR）。多条件时建议**加括号**明确意图：

```sql
-- 可能产生误解（AND 优先）
SELECT * FROM t WHERE a = 1 OR b = 2 AND c = 3;

-- 明确意图
SELECT * FROM t WHERE (a = 1 OR b = 2) AND c = 3;
```

### 3.2 文本连接与 ||

```sql
SELECT name || ' <' || email || '>' AS contact FROM students;
-- 或 concat 函数（自动处理 NULL）
SELECT concat(name, ' (', contactable, ')') FROM students;
```

`||` 遇 NULL 会得到 NULL；`concat()` 会忽略 NULL（更宽容）。

### 3.3 IS DISTINCT FROM

`NULL = NULL` 结果为 NULL（而非 true），比较 NULL 需 `IS NULL`。若想「等于」比较时把 NULL 当普通值，用 **`IS DISTINCT FROM`**：

```sql
SELECT 1 IS NOT DISTINCT FROM 1 AS eq,      -- true
       NULL IS NOT DISTINCT FROM NULL AS neq_null;  -- true
```

用于比较两系列值是否「不同（含 NULL 相等）」。

---

## 四、关键知识点总结

- **SELECT**：投影、别名 `AS`、字面量/计算列。
- **WHERE**：比较、`BETWEEN/IN`、逻辑 `AND/OR/NOT`。
- **LIKE/ILIKE**：`%`/`_` 通配，ILIKE 不区分大小写。
- **ORDER BY**：多列、`ASC/DESC`、`NULLS FIRST/LAST`。
- **LIMIT/OFFSET**：分页；大表用 keyset 分页优化。
- **DISTINCT**：去重；`DISTINCT ON (col)` 每组分一行。
- **CASE**：分支表达式（WHEN-THEN-ELSE / 简易写法）。
- **NULL**：三值逻辑，用 `COALESCE/NULLIF` 处理，`IS DISTINCT FROM` 比较含 NULL 的相等。

---

## 五、实战练习

### 练习一：01-select-where.sql —— 基础查询与过滤

**任务描述**：练习投影、WHERE、比较/逻辑/范围运算符、LIKE/ILIKE。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day05 - DQL查询与运算符/Code/01-select-where.sql"
```

### 练习二：02-order-paging-case.sql —— 排序分页与 CASE

**任务描述**：练习 ORDER BY、LIMIT/OFFSET、DISTINCT ON、CASE 分支、COALESCE/NULLIF。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day05 - DQL查询与运算符/Code/02-order-paging-case.sql"
```

### 练习三：实站查询

基于 products 表写 5 个查询：价格区间过滤、ILIKE 搜索、按库存排序取前 3、CASE 分级、COALESCE 兜底显示。

---

## 下节预告

下一节 **Day06** 将进入 **聚合与分组查询**：掌握聚合函数、GROUP BY、HAVING，重点学习 PostgreSQL 的聚合 `FILTER` 与数组聚合等特色能力。