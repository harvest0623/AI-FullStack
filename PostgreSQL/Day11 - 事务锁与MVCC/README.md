# Day11 - 事务、锁与 MVCC

> 本章节掌握 PostgreSQL 的事务与并发控制。理解事务 ACID、`BEGIN/COMMIT/ROLLBACK`、隔离级别、行级锁 `FOR UPDATE/SKIP LOCKED`，以及 MVCC 多版本并发机制——这是保证数据库并发正确性的核心。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 事务与 ACID](#21-事务与-acid)
  - [2.2 BEGIN/COMMIT/ROLLBACK](#22-begincommitrollback)
  - [2.3 隔离级别的设置](#23-隔离级别的设置)
  - [2.4 幻读/脏读/不可重复读](#24-幻读脏读不可重复读)
  - [2.5 行级锁：FOR UPDATE / SKIP LOCKED](#25-行级锁for-update--skip-locked)
  - [2.6 MVCC 多版本机制](#26-mvcc-多版本机制)
  - [2.7 死锁与避免](#27-死锁与避免)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 隔离级别对照表](#31-隔离级别对照表)
  - [3.2 锁类型概览](#32-锁类型概览)
  - [3.3 一致性快照读](#33-一致性快照读)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **理解事务 ACID**：原子性/一致性/隔离性/持久性。
2. **控制事务**：`BEGIN/COMMIT/ROLLBACK`、`SAVEPOINT`。
3. **设置隔离级别**与理解各级别差异。
4. **行级锁**：`FOR UPDATE`、`SKIP LOCKED` 的应用。
5. **理解 MVCC**：读写不互斥、快照读机制。

---

## 二、理论知识

### 2.1 事务与 ACID

事务是把一系列操作作为**一个整体**，要么全部成功要么全部失败。四大特性：

| 特性 | 含义 |
| --- | --- |
| **A**原子性 | 全成或全败（rollback 回滚） |
| **C**一致性 | 数据从一种有效态到另一种有效态 |
| **I**隔离性 | 事务间相互隔离（受隔离级别控制） |
| **D**持久性 | 提交后数据永久保存 |

### 2.2 BEGIN/COMMIT/ROLLBACK

```sql
BEGIN;                     -- 开始事务（等价 START TRANSACTION）
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;                    -- 提交，全部生效

-- 出错时回滚
BEGIN;
UPDATE accounts SET balance = balance - 500 WHERE id = 1;
ROLLBACK;                  -- 撤销本次事务所有修改
```

用 `SAVEPOINT` 可局部回滚：

```sql
BEGIN;
UPDATE ... ;
SAVEPOINT sp1;
UPDATE ...;
ROLLBACK TO SAVEPOINT sp1;   -- 只撤销 sp1 之后的操作
COMMIT;
```

### 2.3 隔离级别的设置

```
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
-- 或 SHOW default_transaction_isolation; DEFAULE_READ_COMMITTED
```

PostgreSQL 4 个隔离级别：Read Uncommitted、Read Committed、Repeatable Read、Serializable。

### 2.4 幻读/脏读/不可重复读

| 问题 | 含义 |
| --- | --- |
| 脏读 | 读到未提交数据 |
| 不可重复读 | 同一查询两次结果不同 |
| 幻读 | 范围查询出现「幽灵」行 |

PostgreSQL 默认 **Read Committed**，已避免脏读；Repeatable Read 避免不可重复读与幻读（PG 实现得比标准更强）。

### 2.5 行级锁：FOR UPDATE / SKIP LOCKED

用 `SELECT ... FOR UPDATE` 锁定选中的行，防止并发同时修改：

```sql
-- 写法一：锁定该行，直到事务结束
BEGIN;
SELECT * FROM inventory WHERE product_id = 5 FOR UPDATE;
-- 修改并提交
COMMIT;

-- 读锁
SELECT * FROM books WHERE id = 3 FOR SHARE;

-- SKIP LOCKED：跳过已被锁定的行（任务队列去重分发）
BEGIN;
SELECT * FROM queue WHERE status='pending' ORDER BY id
  FOR UPDATE SKIP LOCKED LIMIT 1;
```

`SKIP LOCKED` 非常适合「队列 worker 抢单」场景。

### 2.6 MVCC 多版本机制

PostgreSQL 用 **MVCC（多版本并发控制）**：每个事务看到的是**自己的快照**，读写互不阻塞。

- 写不阻塞读、读不阻塞写。
- 通过 `xmin/xmax` 事务标记判断行可见性。
- 已删除/更新旧版本残留，由 **VACUUM** 清理。

### 2.7 死锁与避免

两事务互相等待对方持有的锁即死锁。PG 会检测并回滚其一。避免方法：

- 各方**按相同顺序**访问资源。
- 保持事务短小。
- 避免在一个事务里长时间持锁。

---

## 三、核心概念解析

### 3.1 隔离级别对照表

| 隔离级别 | 脏读 | 不可重复读 | 幻读 |
| --- | --- | --- | --- |
| Read Uncommitted | 可能 | 可能 | 可能 |
| Read Committed | 避免 | 可能 | 可能 |
| Repeatable Read | 避免 | 避免 | 避免 |
| Serializable | 避免 | 避免 | 避免 |

PG 的 Repeatable Read 已基本杜绝幻读。

### 3.2 锁类型概览

- **行级锁**：FOR UPDATE(写锁)、FOR SHARE(读锁)、SKIP LOCKED。
- **表级锁**：ACCESS SHARE/SHARE/EXCLUSIVE 等，如 `LOCK TABLE ...`。
- **意向锁**：行锁与表锁间的互斥标记。

### 3.3 一致性快照读

- `READ COMMITTED`：每条语句开始取快照。
- `REPEATABLE READ` / `SERIALIZABLE`：整个事务开始取一次快照，保证多次读一致。

---

## 四、关键知识点总结

- **ACID**：原子性/一致性/隔离性/持久性。
- **BEGIN/COMMIT/ROLLBACK/SAVEPOINT** 控制事务。
- **隔离级别**：默认 Read Committed，可用 Repeatable Read/Serializable。
- **脏读/不可重复读/幻读** 定义与规避。
- **行级锁**：FOR UPDATE / FOR SHARE / SKIP LOCKED。
- **MVCC**：读写互不阻塞、快照读、VACUUM 清理旧版本。
- **死锁**：检测回滚，按统一顺序加锁避免。

---

## 五、实战练习

### 练习一：01-transaction.sql —— 事务控制

**任务描述**：BEGIN/COMMIT/ROLLBACK、SAVEPOINT、转账一致性演示。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day11 - 事务锁与MVCC/Code/01-transaction.sql"
```

### 练习二：02-lock-mvcc.sql —— 行锁与 MVCC

**任务描述**：FOR UPDATE/SKIP LOCKED、事务可见性、隔离级别查询。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day11 - 事务锁与MVCC/Code/02-lock-mvcc.sql"
```

**说明**：锁与 MVCC 的完整效果需在**多个 psql 会话**并发执行才能观察，脚本内用注释提示并发步骤。

### 练习三：任务队列锁实战

设计一个支付回调任务表，用 `FOR UPDATE SKIP LOCKED` 让多个 worker 抢占任务而不重复处理。

---

## 下节预告

下一节 **Day12** 将进入 **视图、存储过程与函数**：掌握视图/物化视图、SQL 函数、PL/pgSQL 函数与触发器。