# Day07 - 多表连接查询

> 本章节掌握 PostgreSQL 的多表关联能力。理解 INNER/LEFT/RIGHT/FULL JOIN 的差异、USING 简化、自连接、LATERAL 子查询，以及 UNION/EXCEPT/INTERSECT 集合运算，把多个表的数据正确关联起来。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 为什么需要连接](#21-为什么需要连接)
  - [2.2 INNER JOIN 内连接](#22-inner-join-内连接)
  - [2.3 LEFT/RIGHT/FULL JOIN 外连接](#23-leftrightfull-join-外连接)
  - [2.4 USING 与 ON](#24-using-与-on)
  - [2.5 自连接](#25-自连接)
  - [2.6 交叉连接 CROSS JOIN](#26-交叉连接-cross-join)
  - [2.7 集合运算 UNiON/EXCEPT/INTERSECT](#27-集合运算-unionexceptintersect)
  - [2.8 LATERAL 横向连接](#28-lateral-横向连接)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 连接类型对比表](#31-连接类型对比表)
  - [3.2 连接与 WHERE 的顺序陷阱](#32-连接与-where-的顺序陷阱)
  - [3.3 多表连接与去重注意](#33-多表连接与去重注意)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **掌握各类 JOIN**：INNER、LEFT、RIGHT、FULL 的区别与适用场景。
2. **使用 USING / ON**：统一连接条件的写法。
3. **自连接**：同一张表关联自身查询层级/对比关系。
4. **交叉连接**：笛卡尔积及其用途。
5. **集合运算**：UNION / EXCEPT / INTERSECT。
6. **LATERAL**：在连接中执行列相关子查询。

---

## 二、理论知识

### 2.1 为什么需要连接

关系型数据库将数据拆散在多张表中（规范化），业务查询往往需要把多张表的数据**按关联键拼在一起**。连接就是基于匹配条件把表横向组合。

典型：`orders`（订单）通过 `user_id` 关联 `users`（用户），查「谁买了什么」。

### 2.2 INNER JOIN 内连接

只返回**两张表中都匹配**的行：

```sql
SELECT u.name, o.order_no, o.amount
FROM users u
JOIN orders o ON o.user_id = u.id;
```

`JOIN` 默认即 `INNER JOIN`。不匹配的行被丢弃。

### 2.3 LEFT/RIGHT/FULL JOIN 外连接

| 类型 | 含义 |
| --- | --- |
| LEFT JOIN | 左边表全部保留，右边无匹配补 NULL |
| RIGHT JOIN | 右边表全部保留，左边无匹配补 NULL |
| FULL JOIN | 两边都保留，无匹配补 NULL |

```sql
-- LEFT JOIN：保留所有用户，没下过单的用户订单列为 NULL
SELECT u.name, o.order_no
FROM users u
LEFT JOIN orders o ON o.user_id = u.id;
```

### 2.4 USING 与 ON

当两表连接列**同名**时，可用 `USING (col)` 简化：

```sql
SELECT * FROM users u JOIN orders o USING (id);
-- 等价于 ON u.id = o.id，且结果里 id 只列一次
```

`ON` 更通用（可写任意条件）：`ON o.user_id = u.id AND o.status = 'paid'`。

### 2.5 自连接

表与自身连接，为每行找一个「伙伴行」。常用于层级（员工-经理）、比较（找出比某人大的人）：

```sql
-- 找到相同城市、分数更高的人
SELECT a.name AS p1, b.name AS p2, a.city, b.score AS higher
FROM users a
JOIN users b ON a.city = b.city AND b.score > a.score;
```

### 2.6 交叉连接 CROSS JOIN

生成笛卡尔积（每行与对方每行组合），通常谨慎使用，用于生成组合/测试数据：

```sql
SELECT * FROM category CROSS JOIN product;   -- 全组合
```

### 2.7 集合运算 UNION/EXCEPT/INTERSECT

把**两个查询的结果集**纵向合并（要求列数、类型一致），并自动去重（用 `ALL` 不去重）：

```sql
SELECT city FROM users_a
UNION
SELECT city FROM users_b;          -- 去重合并

EXCEPT     -- 在左不在右
INTERSECT  -- 交集
```

### 2.8 LATERAL 横向连接

`LATERAL` 使子查询可以**引用左侧表的列**（解决普通子查询无法引用外层列的问题）：

```sql
SELECT u.name, top.amount
FROM users u
LEFT JOIN LATERAL (
  SELECT amount FROM orders o
  WHERE o.user_id = u.id
  ORDER BY amount DESC
  LIMIT 1
) top ON true
WHERE top.amount IS NOT NULL;
```

LATERAL 与 LIMIT 结合，可实现「每个用户取最近/最大的一条」。

---

## 三、核心概念解析

### 3.1 连接类型对比表

| 连接 | 返回行 | 无匹配行 |
| --- | --- | --- |
| INNER JOIN | 匹配 | 两侧都丢弃 |
| LEFT JOIN | 左表全部 + 右表匹配 | 右补 NULL |
| RIGHT JOIN | 右表全部 + 左表匹配 | 左补 NULL |
| FULL JOIN | 两侧全部 | 对应侧补 NULL |
| CROSS JOIN | 笛卡尔积 | — |

### 3.2 连接与 WHERE 的顺序陷阱

在 `LEFT JOIN` 中，把右表的过滤条件放进 `WHERE` 会**使 LEFT 退化成 INNER**（因为 WHERE 过滤了 NULL 行）：

```sql
-- 这会把没订单的用户(NULL)也过滤掉，不再是 "所有用户"
SELECT u.name, o.amount
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
WHERE o.amount > 100;      -- ❌ NULL 行被过滤

-- 正确做法：把条件放到 ON 里
SELECT u.name, o.amount
FROM users u
LEFT JOIN orders o ON o.user_id = u.id AND o.amount > 100;
```

### 3.3 多表连接与去重注意

- 一对多连接会产生**行膨胀**（一个用户多条订单 → 重复该用户的行），聚合时注意 `COUNT(DISTINCT ...)`。
- 用 `DISTINCT` 或子查询先按粒度过。
- 给表起清晰别名（`u`、`o`、`c`）避免命名混乱。

---

## 四、关键知识点总结

- **INNER JOIN**：仅匹配行，默认连接。
- **LEFT/RIGHT/FULL JOIN**：外连接，保留某侧所有行。
- **USING(同名列)** vs **ON(任意条件)**。
- **自连接**：表 join 自身解决层级/对比。
- **CROSS JOIN**：笛卡尔积。
- **LATERAL**：子查询引用左侧列，配合 LIMIT 取每行 Top1。
- **集合运算**：UNION(去重)/UNION ALL/EXCEPT/INTERSECT。

---

## 五、实战练习

### 练习一：01-join-basic.sql —— 各类 JOIN 与 USING

**任务描述**：建 users/orders 表，演示 INNER、LEFT、RIGHT、FULL JOIN 与 USING。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day07 - 多表连接查询/Code/01-join-basic.sql"
```

### 练习二：02-self-lateral-union.sql —— 自连接、LATERAL 与集合运算

**任务描述**：自连接（同城更高分）、LATERAL 取每人最高订单、UNION/EXCEPT/INTERSECT。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day07 - 多表连接查询/Code/02-self-lateral-union.sql"
```

### 练习三：复杂统计

基于 users/orders/order_items/products 四表，查询「每个用户最近一笔订单及其包含的商品名称」。

---

## 下节预告

下一节 **Day08** 将进入 **子查询与 CTE**：掌握标量/行/存在性子查询与 `WITH`（Common Table Expression），特别是 `WITH RECURSIVE` 递归查询树形/层级结构。