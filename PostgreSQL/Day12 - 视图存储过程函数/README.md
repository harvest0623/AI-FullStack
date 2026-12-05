# Day12 - 视图、存储过程与函数

> 本章节掌握 PostgreSQL 的数据库对象编程。理解普通视图与物化视图、SQL 函数、PL/pgSQL 函数与触发器，让复杂逻辑沉淀到数据库层复用。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 视图（View）](#21-视图view)
  - [2.2 物化视图（Materialized View）](#22-物化视图materialized-view)
  - [2.3 SQL 函数](#23-sql-函数)
  - [2.4 PL/pgSQL 过程化函数](#24-plpgsql-过程化函数)
  - [2.5 存储过程 PROCEDURE](#25-存储过程-procedure)
  - [2.6 触发器 Trigger](#26-触发器-trigger)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 视图 vs 物化视图](#31-视图-vs-物化视图)
  - [3.2 函数 vs 存储过程](#32-函数-vs-存储过程)
  - [3.3 触发器类型与时机](#33-触发器类型与时机)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **创建与管理视图**：简化查询、封装逻辑。
2. **物化视图**：加速复杂报表，`REFRESH` 刷新。
3. **编写 SQL 函数**：`LANGUAGE sql`。
4. **编写 PL/pgSQL 函数**：变量、条件、循环、异常。
5. **创建触发器**：自动执行审计/校验。

---

## 二、理论知识

### 2.1 视图（View）

视图是**保存了的查询**，如同虚拟表，每次查询实时执行底层 SQL：

```sql
CREATE VIEW v_orders_overview AS
SELECT u.name AS user_name, o.order_no, o.amount
FROM users u JOIN orders o ON o.user_id = u.id
WHERE o.amount > 100;

-- 使用
SELECT * FROM v_orders_overview;
```

优点：简化、复用、隐藏列/逻辑。缺点：不存数据，每次实时算。

### 2.2 物化视图（Materialized View）

物化视图**把查询结果实际存盘**，查询更快，但需手动刷新：

```sql
-- 建
CREATE MATERIALIZED VIEW mv_city_stats AS
SELECT city, COUNT(*) AS cnt, AVG(score) AS avg_s
FROM users GROUP BY city;

-- 查询
SELECT * FROM mv_city_stats;

-- 刷新（需重建）
REFRESH MATERIALIZED VIEW mv_city_stats;

-- 并发刷新（需有唯一索引，避免锁表）
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_city_stats;
```

### 2.3 SQL 函数

用 `LANGUAGE sql`，纯 SQL 简单封装，可声明参数：

```sql
CREATE FUNCTION sum_two(a int, b int)
RETURNS int AS $$
  SELECT a + b;
$$ LANGUAGE sql IMMUTABLE;

SELECT sum_two(2, 3);   -- 5
```

`IMMUTABLE` 标记纯函数，优化器可更好缓存。

### 2.4 PL/pgSQL 过程化函数

`LANGUAGE plpgsql` 支持变量、条件、循环、异常：

```sql
CREATE FUNCTION get_discount(amt numeric)
RETURNS numeric AS $$
DECLARE
  disc numeric;
BEGIN
  IF amt > 1000 THEN
    disc := amt * 0.1;
  ELSE
    disc := 0;
  END IF;
  RETURN disc;
END;
$$ LANGUAGE plpgsql;
```

### 2.5 存储过程 PROCEDURE

过程不支持返回值（用 `CALL` 调用），适合批处理：

```sql
CREATE PROCEDURE update_all_prices(rate numeric)
AS $$
BEGIN
  UPDATE products SET price = price * rate;
END;
$$ LANGUAGE plpgsql;

CALL update_all_prices(1.1);
```

函数用 `SELECT fn()`，过程用 `CALL proc()`。

### 2.6 触发器 Trigger

在表上 INSERT/UPDATE/DELETE 前后自动执行函数（函数需返回 `trigger`）：

```sql
-- 审计日志表
CREATE TABLE audit_log (id serial, tbl text, action text, ts timestamptz DEFAULT now());

-- 触发器函数
CREATE FUNCTION trg_audit() RETURNS trigger AS $$
BEGIN
  INSERT INTO audit_log(tbl, action) VALUES (TG_TABLE_NAME, TG_OP);
  RETURN NEW;   -- 或 NULL(取消操作)
END;
$$ LANGUAGE plpgsql;

-- 绑定
CREATE TRIGGER trg_users_audit
AFTER UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION trg_audit();
```

`BEFORE`（改前）/`AFTER`（改后）、`FOR EACH ROW`/`STATEMENT`。

---

## 三、核心概念解析

### 3.1 视图 vs 物化视图

| 维度 | 视图 | 物化视图 |
| --- | --- | --- |
| 存储 | 不存数据 | 存数据 |
| 性能 | 每次实时执行 | 更快（物化） |
| 数据新鲜度 | 实时 | 需 REFRESH |
| 空间 | 无 | 占用存储 |
| 适用 | 简单封装 | 复杂/慢报表 |

### 3.2 函数 vs 存储过程

| 维度 | 函数 | 存储过程 |
| --- | --- | --- |
| 返回值 | 必须返回 | 不一定 |
| 调用 | `SELECT fn()` | `CALL proc()` |
| 用途 | 计算返回结果 | 执行批处理 |

### 3.3 触发器类型与时机

- **BEFORE / AFTER**（前后触发）。
- **FOR EACH ROW**（每行触发）/ **FOR EACH STATEMENT**（每语句触发一次）。
- 返回 `NEW` 放行、返回 `NULL` 时（BEFORE INSERT/UPDATE）可取消该行处理。

---

## 四、关键知识点总结

- **视图**：虚拟表，复用/隐藏查询逻辑。
- **物化视图**：存盘提速、`REFRESH [CONCURRENTLY]` 刷新。
- **SQL 函数**：`LANGUAGE sql`，纯 SQL 封装。
- **PL/pgSQL 函数**：过程化逻辑、DECLARE/IF/LOOP/异常。
- **存储过程**：`CALL` 调用，不适合返回结果。
- **触发器**：表操作前后自动执行，配合审计/校验。

---

## 五、实战练习

### 练习一：01-view-matview.sql —— 视图与物化视图

**任务描述**：创建视图、物化视图，查询与刷新。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day12 - 视图存储过程函数/Code/01-view-matview.sql"
```

### 练习二：02-function-trigger.sql —— 函数、存储过程与触发器

**任务描述**：SQL/PLpgSQL 函数、存储过程、审计触发器。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day12 - 视图存储过程函数/Code/02-function-trigger.sql"
```

### 练习三：库存触发器实战

写一个 BEFORE UPDATE 触发器，禁止把库存更改为负数，并把超限操作记入日志。

---

## 下节预告

下一节 **Day13** 将进入 **权限、备份与恢复**：掌握角色/用户、GRANT/REVOKE、行级安全（RLS）、pg_dump 备份与恢复，以及用 Python 连接 PostgreSQL。