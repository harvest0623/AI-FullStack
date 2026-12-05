# Day10 - 索引与执行计划

> 本章节掌握 PostgreSQL 的索引体系与性能优化。理解 B-tree 及各索引类型、普通/唯一/表达式/部分/覆盖索引，学会用 `EXPLAIN ANALYZE` 解读执行计划并按场景选择合适的索引。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 什么是索引](#21-什么是索引)
  - [2.2 索引类型概览](#22-索引类型概览)
  - [2.3 常用索引类型 B-tree/GIN/GiST/BRIN](#23-常用索引类型-b-treegingistbrin)
  - [2.4 单列/多列/唯一索引](#24-单列多列唯一索引)
  - [2.5 表达式索引与部分索引](#25-表达式索引与部分索引)
  - [2.6 覆盖索引](#26-覆盖索引)
  - [2.7 EXPLAIN 执行计划](#27-explain-执行计划)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 全表扫描 vs 索引扫描](#31-全表扫描-vs-索引扫描)
  - [3.2 索引失效场景](#32-索引失效场景)
  - [3.3 多列索引顺序](#33-多列索引顺序)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **理解索引原理**与代价（加速读、拖慢写）。
2. **区分索引类型**：B-tree、GIN、GiST、BRIN 及适用场景。
3. **创建各类索引**：唯一、多列、表达式、部分、覆盖。
4. **读懂 EXPLAIN**：扫描方式、Seq/Index Scan、位图、cost 认识。
5. **判断索引失效**场景并规避。

---

## 二、理论知识

### 2.1 什么是索引

索引是**数据的快速查找结构**（类似书的目录），避免每次查询都全表扫描。它牺牲写入/存储换取读取速度，且维护需要成本。

### 2.2 索引类型概览

| 类型 | 特点 / 适用 |
| --- | --- |
| B-tree | 默认，等值/范围/排序/去重 |
| GIN | 数组、JSONB、全文检索（倒排） |
| GiST | 几何、全文、最近邻 |
| BRIN | 超大表、数据有序、范围压缩 |
| Hash | 等值查找（较少用） |

### 2.3 常用索引类型 B-tree/GIN/GiST/BRIN

```sql
-- GIN：加速 JSONB 与数组查询
CREATE INDEX idx_users_meta ON users USING GIN (meta);

-- GIN：全文检索
CREATE INDEX idx_docs_fts ON docs USING GIN (to_tsvector('english', body));

-- GiST：空间/几何（PostGIS）
CREATE INDEX idx_geo ON places USING GIST (coord);

-- BRIN：数据物理有序的大表（省空间）
CREATE INDEX idx_logs_time ON logs USING BRIN (created_at);
```

### 2.4 单列/多列/唯一索引

```sql
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_user_date ON orders(user_id, created_at);  -- 多列
CREATE UNIQUE INDEX idx_users_email ON users(email);                -- 唯一
```

多列索引遵循「最左前缀」原则。

### 2.5 表达式索引与部分索引

```sql
-- 表达式索引：对函数结果建索引（否则 ON lower(name) 无法用普通索引）
CREATE INDEX idx_users_lower_name ON users(lower(name));
SELECT * FROM users WHERE lower(name) = '张三';

-- 部分索引：只索引满足条件的行（减小体积，命中率高）
CREATE INDEX idx_orders_active ON orders(amount)
  WHERE status = 'active';
```

### 2.6 覆盖索引

索引包含查询所需的全部列，可直接从索引返回而不回表：

```sql
CREATE INDEX idx_users_city_score ON users(city, score);
SELECT city, score FROM users WHERE city = '北京';
-- 此时所需列都在索引内 → Index Only Scan
```

### 2.7 EXPLAIN 执行计划

`EXPLAIN` 展示计划，`EXPLAIN ANALYZE` 实际执行并给耗时：

```
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM users WHERE city='北京';
```

关键节点解读：
- **Seq Scan**：全表扫描（无索引或索引不适用）。
- **Index Scan**：走索引。
- **Index Only Scan**：覆盖索引，不回表。
- **Bitmap Heap Scan**：位图，命中率高时用堆回表。
- **cost=... rows=... width=...**：估算代价/行数/宽度。
- **actual time=... rows=...**：实际耗时/行数。

---

## 三、核心概念解析

### 3.1 全表扫描 vs 索引扫描

- **Seq Scan**：数据量小时很快，提前读取了部分，无随机 IO。
- **Index Scan**：随机 IO，但命中率低时快。
- 优化器按估算 cost 选择，不一定是「有索引就走索引」。

### 3.2 索引失效场景

- 在索引列上使用函数：`WHERE year(created_at)=2024`（应改范围，或用表达式索引）。
- 对列强转：`WHERE id::text = '1'`。
- 前导通配：`LIKE '%abc'`（正常 `abc%` 可用）。
- OR 未拆分、隐式类型转换等。

### 3.3 多列索引顺序

把**等值条件列放在前面、范围/排序列放后面**，最左前缀匹配。`(user_id, created_at)` 适合 `WHERE user_id=? ORDER BY created_at`。

---

## 四、关键知识点总结

- **索引类型**：B-tree(默认)、GIN(JSON/数组/全文)、GiST(几何/全文)、BRIN(大表范围)。
- **唯一/多列/表达式/部分/覆盖索引** 使用场景。
- **EXPLAIN (ANALYZE, BUFFERS)** 解读扫描方式与耗时。
- **Cost / rows / width** 理解优化器估算。
- **最左前缀** 与 **函数包裹导致索引失效**。

---

## 五、实战练习

### 练习一：01-index-create.sql —— 各类索引创建与测试

**任务描述**：建大表，创建普通/唯一/表达式/部分/覆盖索引，测试查询。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day10 - 索引与执行计划/Code/01-index-create.sql"
```

### 练习二：02-explain.sql —— 执行计划解读

**任务描述**：用 `EXPLAIN ANALYZE` 对比有无索引时的扫描方式与耗时。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day10 - 索引与执行计划/Code/02-explain.sql"
```

### 练习三：索引调优实战

给 `orders(user_id, created_at, status)` 设计一组索引，覆盖常见查询（按用户查订单、按状态计数、按时间范围）。

---

## 下节预告

下一节 **Day11** 将进入 **事务、锁与 MVCC**：掌握事务 ACID、`BEGIN/COMMIT/ROLLBACK`、隔离级别、行级锁 `FOR UPDATE/SKIP LOCKED` 与 MVCC 并发机制。