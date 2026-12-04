# Day06 - 聚合与分组查询

> 本章节掌握 PostgreSQL 的聚合统计能力。掌握聚合函数、`GROUP BY` 分组、`HAVING` 过滤，重点学习 `FILTER` 条件聚合与数组/布尔聚合等 PostgreSQL 特色。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 聚合函数](#21-聚合函数)
  - [2.2 GROUP BY 分组](#22-group-by-分组)
  - [2.3 HAVING 过滤](#23-having-过滤)
  - [2.4 聚合与 GROUP BY 的列规则](#24-聚合与-group-by-的列规则)
  - [2.5 FILTER 条件聚合](#25-filter-条件聚合)
  - [2.6 数组与布尔聚合](#26-数组与布尔聚合)
  - [2.7 GROUPING SETS 等](#27-grouping-sets-等)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 WHERE vs HAVING](#31-where-vs-having)
  - [3.2 聚合与 NULL](#32-聚合与-null)
  - [3.3 技巧：CASE 结合聚合](#33-技巧case-结合聚合)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **使用聚合函数**：COUNT/SUM/AVG/MIN/MAX。
2. **GROUP BY 分组统计**：按维度分组聚合。
3. **HAVING 过滤**：对聚合结果过滤（区别于 WHERE）。
4. **FILTER 条件聚合**：在同一分组内统计满足条件的子集。
5. **数组/布尔聚合**：array_agg/string_agg/bool_and 等。

---

## 二、理论知识

### 2.1 聚合函数

聚合函数处理一组行，返回单个汇总值：

```sql
SELECT
  COUNT(*) AS 总行数,
  COUNT(score) AS 非空score数,     -- COUNT(列) 忽略 NULL
  SUM(score) AS 总分,
  AVG(score) AS 平均分,
  MIN(score) AS 最低分,
  MAX(score) AS 最高分
FROM users;
```

常用聚合：`COUNT`、`SUM`、`AVG`、`MIN`、`MAX` 及 `stddev`、`variance` 等统计函数。

### 2.2 GROUP BY 分组

按一列或多列分组，对每组分别聚合：

```sql
SELECT city, COUNT(*) AS 人数, AVG(score) AS 平均分
FROM users
GROUP BY city;

-- 多列分组
SELECT city, status, COUNT(*) AS cnt
FROM users
GROUP BY city, status;
```

分组后，SELECT 中**非聚合列必须出现在 GROUP BY 中**（否则 SQL 非法）。

### 2.3 HAVING 过滤

**HAVING** 在分组完成后对**分组聚合结果**过滤：

```sql
SELECT city, AVG(score) AS avg_score
FROM users
GROUP BY city
HAVING AVG(score) > 70;    -- 只保留平均分>70的分组
```

### 2.4 聚合与 GROUP BY 的列规则

- 有 `GROUP BY` 时，SELECT 的非聚合列必须来自分组键。
- 无 `GROUP BY` 的聚合作用于整表（返回一行）。
- 混合使用会有歧义，例如：

```sql
-- 错误示例：name 不在 GROUP BY 中
SELECT city, name, COUNT(*) FROM users GROUP BY city;  -- ❌ 非法
```

### 2.5 FILTER 条件聚合

**`FILTER (WHERE 条件)`** 是 PostgreSQL 特色：对某一聚合只统计满足条件的行，且无需子查询：

```sql
SELECT
  COUNT(*)                                 AS total,
  COUNT(*) FILTER (WHERE score >= 75)      AS 良好以上,
  COUNT(*) FILTER (WHERE score >= 90)      AS 优秀,
  ROUND(AVG(score) FILTER (WHERE score IS NOT NULL), 1) AS 有效平均分
FROM users;
```

一个分组内可同时算多个条件子集，非常强大、可读性强。

### 2.6 数组与布尔聚合

PostgreSQL 提供把多行聚合成数组/字符串的聚合：

```sql
-- 字符串聚合（类似 MySQL GROUP_CONCAT）
SELECT city, string_agg(name, ', ') AS 成员
FROM users
GROUP BY city;

-- 数组聚合
SELECT city, array_agg(name ORDER BY name) AS members_arr
FROM users
GROUP BY city;

-- 布尔聚合
SELECT city,
       bool_and(status = 'active') AS 全部active,   -- 全 true 才 true
       bool_or(score >= 90)       AS 存在90分
FROM users
GROUP BY city;
```

### 2.7 GROUPING SETS 等

高级分组（多维统计）：

```sql
-- 多级小计
SELECT city, status, COUNT(*)
FROM users
GROUP BY GROUPING SETS ((city), (city, status), ());

-- ROLLUP：递减层级小计（city → 合计）
SELECT city, status, COUNT(*)
FROM users
GROUP BY ROLLUP (city, status);

-- CUBE：全组合
SELECT city, status, COUNT(*) FROM users GROUP BY CUBE (city, status);
```

- `GROUPING SETS`：自定义多组小计集合。
- `ROLLUP`：沿层次汇总（常用于报表）。
- `CUBE`：各维度全组合小计。

---

## 三、核心概念解析

### 3.1 WHERE vs HAVING

| 维度 | WHERE | HAVING |
| --- | --- | --- |
| 时机 | 分组聚合**前**对行过滤 | 分组聚合**后**对结果过滤 |
| 能否用聚合 | 不能 | 能 |
| 位置 | 聚合函数之前的查询 | GROUP BY 之后 |
| 例子 | `WHERE city='北京'`（筛行） | `HAVING COUNT(*)>2`（筛组） |

### 3.2 聚合与 NULL

- `COUNT(*)` 计行数含 NULL；`COUNT(列)` 只计非 NULL。
- `SUM/AVG` 忽略 NULL；全 NULL 时 `SUM` 返回 NULL。
- `MIN/MAX` 忽略 NULL。
- 用 `COALESCE` 给聚合结果兜底：`COALESCE(SUM(x), 0)`。

### 3.3 技巧：CASE 结合聚合

用 `CASE` 分支在聚合内部做条件计数（等价 FILTER 性能）：

```sql
SELECT city,
       COUNT(CASE WHEN score >= 75 THEN 1 END) AS 良好数
FROM users
GROUP BY city;
```

等价 `FILTER` 更简洁（PostgreSQL 推荐 FILTER）。

---

## 四、关键知识点总结

- **聚合函数**：COUNT/SUM/AVG/MIN/MAX/stdev。
- **GROUP BY**：按维度分组，SELECT 非聚合列需在分组键内。
- **HAVING**：对分组结果过滤，可用聚合函数。
- **WHERE vs HAVING**：WHERE 先筛行、HAVING 后筛组。
- **FILTER 条件聚合**：`COUNT(*) FILTER (WHERE ...)` 分条件统计（PG 特色）。
- **数组/字符串聚合**：`array_agg`、`string_agg`。
- **布尔聚合**：`bool_and`/`bool_or`。
- **多维分组**：GROUPING SETS / ROLLUP / CUBE。

---

## 五、实战练习

### 练习一：01-aggregate-basic.sql —— 基础聚合与分组

**任务描述**：练习聚合函数、GROUP BY、HAVING、多列分组。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day06 - 聚合与分组查询/Code/01-aggregate-basic.sql"
```

### 练习二：02-filter-array.sql —— FILTER 与数组聚合

**任务描述**：练习 FILTER 条件聚合、string_agg/array_agg、bool_and/or、ROLLUP。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day06 - 聚合与分组查询/Code/02-filter-array.sql"
```

### 练习三：报表统计

基于 orders 表（自行建），按月份统计订单数、总金额、客单价，并用 FILTER 统计新老客户。

---

## 下节预告

下一节 **Day07** 将进入 **多表连接查询**：掌握 INNER/LEFT/RIGHT/FULL JOIN、自连接、LATERAL 子查询与集合运算，把多个表的数据正确关联起来。