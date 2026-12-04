# Day08 - 子查询与 CTE

> 本章节掌握 PostgreSQL 的嵌套查询能力。理解标量/行/存在性子查询，掌握 Common Table Expression（`WITH`），重点突破 `WITH RECURSIVE` 递归查询树形/层级结构。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 什么是子查询](#21-什么是子查询)
  - [2.2 标量子查询](#22-标量子查询)
  - [2.3 WHERE 中的子查询](#23-where-中的子查询)
  - [2.4 IN / EXISTS / ANY / ALL](#24-in--exists--any--all)
  - [2.5 FROM 子查询（派生表）](#25-from-子查询派生表)
  - [2.6 CTE：WITH 公共表表达式](#26-ctewith-公共表表达式)
  - [2.7 递归 CTE：WITH RECURSIVE](#27-递归-ctewith-recursive)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 相关子查询 vs 非相关子查询](#31-相关子查询-vs-非相关子查询)
  - [3.2 EXISTS vs IN 性能](#32-exists-vs-in-性能)
  - [3.3 递归 CTE 的执行机制](#33-递归-cte-的执行机制)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **编写标量子查询**：在 SELECT/WHERE 中返回单值。
2. **使用 IN / EXISTS / ANY / ALL** 过滤。
3. **FROM 派生表**：把子查询当表用。
4. **WITH CTE**：拆分复杂查询，提升可读性。
5. **WITH RECURSIVE**：递归解决树形/层级/序列问题。

---

## 二、理论知识

### 2.1 什么是子查询

子查询是**嵌套在其他语句中的完整 SELECT**，返回标量、单列多行、或多列结果集。可出现在 SELECT、FROM、WHERE、HAVING 中。

### 2.2 标量子查询

返回**一行一列**的值，常用于 SELECT 投影：

```sql
SELECT name,
       (SELECT MAX(score) FROM users) AS max_score
FROM users;
```

### 2.3 WHERE 中的子查询

用于比较过滤：

```sql
-- 找出分数高于平均分的人
SELECT name, score FROM users
WHERE score > (SELECT AVG(score) FROM users);
```

### 2.4 IN / EXISTS / ANY / ALL

```sql
WHERE city IN (SELECT city FROM vip_cities)         -- 在集合内
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.uid = u.id)  -- 存在性
WHERE score > ANY (SELECT score FROM group_top)      -- 大于任一
WHERE score > ALL (SELECT score FROM group_top)      -- 大于所有
```

- `IN` 等价 `= ANY`。
- `EXISTS` 通常用于「相关子查询」。

### 2.5 FROM 子查询（派生表）

把子查询作为**临时表**出现在 FROM 中，必须起别名：

```sql
SELECT city, cnt
FROM (
  SELECT city, COUNT(*) AS cnt FROM users GROUP BY city
) AS t
WHERE cnt > 2;
```

### 2.6 CTE：WITH 公共表表达式

用 `WITH` 定义命名的临时结果集，随后可多次引用，显著提高可读性：

```sql
WITH city_stats AS (
  SELECT city, COUNT(*) AS cnt, AVG(score) AS avg_s
  FROM users GROUP BY city
)
SELECT * FROM city_stats WHERE cnt > 2;
```

可定义多个 CTE，逗号分隔，后一个可引用前一个。

### 2.7 递归 CTE：WITH RECURSIVE

用于查询**树形/层级**结构（BOM、菜单、组织架构、好友链）。结构分两部分：

```sql
WITH RECURSIVE cte AS (
  -- 锚点（递归起点，非递归项）
  SELECT id, name, parent_id, 1 AS depth FROM category WHERE parent_id IS NULL
  UNION ALL
  -- 递归项（引用 cte 自身）
  SELECT c.id, c.name, c.parent_id, cte.depth + 1 FROM category c
  JOIN cte ON c.parent_id = cte.id
)
SELECT * FROM cte;
```

锚点先执行，递归项不断把新增行喂给下一次迭代，直到无新行。

---

## 三、核心概念解析

### 3.1 相关子查询 vs 非相关子查询

- **非相关**：子查询不引用外层列，先执行一次拿到结果，如 `AVG(score)`。
- **相关子查询**：子查询引用外层表的列（如 `o.uid = u.id`），每行执行一次，典型配合 `EXISTS`。

```sql
-- 相关子查询：有订单的用户
SELECT name FROM users u
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.uid = u.id);
```

### 3.2 EXISTS vs IN 性能

- `IN (子查询)`：先物化子查询结果，若结果大且未索引可能较慢。
- `EXISTS`：逐行判断，配合合适索引通常更高效，尤其子查询结果集很大时。
- 现代优化器多会改写，但理解语义仍很重要。

### 3.3 递归 CTE 的执行机制

1. 执行**锚点**部分，得到初始结果集。
2. 用当前结果集执行**递归项**，产生新行。
3. 新行拼入结果集并作为下一轮输入。
4. 反复直到递归项不再产生新行。
5. 可加 `LIMIT` 或用层级条件防止死循环（默认深度受 `max_recursive_iterations` 限制）。

---

## 四、关键知识点总结

- **子查询位置**：SELECT / FROM / WHERE / HAVING。
- **标量子查询**：返回单值。
- **IN / EXISTS / ANY / ALL**：集合与存在性判断。
- **派生表**：`FROM (SELECT ...) AS t`。
- **WITH CTE**：命名临时结果集，可复用、可读性强。
- **WITH RECURSIVE**：锚点 + 递归项，解决树形层级查询。

---

## 五、实战练习

### 练习一：01-subquery.sql —— 标量/WHERE/派生表子查询

**任务描述**：标量子查询、高于平均值、IN/EXISTS/ANY/ALL、FROM 派生表。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day08 - 子查询与CTE/Code/01-subquery.sql"
```

### 练习二：02-cte-recursive.sql —— CTE 与递归查询

**任务描述**：定义多个 CTE、递归查询分类树/数字序列。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day08 - 子查询与CTE/Code/02-cte-recursive.sql"
```

### 练习三：树形查询实战

建一个 `employees(id, name, manager_id)` 表，用递归 CTE 导出整个组织树的层级与路径。

---

## 下节预告

下一节 **Day09** 将进入 **函数与窗口函数**：掌握常用字符串/日期/数值函数，重点学习窗口函数 `OVER(PARTITION BY ...)` 实现排行、累计、分区统计。