-- ============================================================
-- 文件名称: 01-transaction.sql
-- 文件用途: Day11 事务控制
--           演示 BEGIN/COMMIT/ROLLBACK、SAVEPOINT、转账一致性
-- 执行方式: psql -U postgres -d mydb -f 01-transaction.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备账户表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS accounts;

CREATE TABLE accounts (
  id      SERIAL PRIMARY KEY,
  name    VARCHAR(50) NOT NULL,
  balance NUMERIC(10,2) NOT NULL CHECK (balance >= 0)
);

INSERT INTO accounts (name, balance) VALUES
  ('张三', 1000.00),
  ('李四', 0.00);

-- ------------------------------------------------------------
-- 1. 完整事务：转账 200（幂等，一次性执行）
--    两条 UPDATE 必须同时成功，用 COMMIT 提交
-- ------------------------------------------------------------
BEGIN;
  UPDATE accounts SET balance = balance - 200 WHERE name = '张三';
  UPDATE accounts SET balance = balance + 200 WHERE name = '李四';
COMMIT;

SELECT * FROM accounts ORDER BY id;

-- ------------------------------------------------------------
-- 2. ROLLBACK 回滚：若第二步失败则全部撤销
-- ------------------------------------------------------------
BEGIN;
  UPDATE accounts SET balance = balance - 500 WHERE name = '张三';
  -- 模拟第二步出错（如余额不足，就不执行增加）
ROLLBACK;

-- 回滚后张三余额不变
SELECT name, balance FROM accounts WHERE name = '张三';

-- ------------------------------------------------------------
-- 3. 用约束阻止负余额（违反 CHECK 会报错）
--    可置于事务中验证自动失败
-- ------------------------------------------------------------
BEGIN;
  UPDATE accounts SET balance = balance - 100000 WHERE name = '张三';  -- ❌ 违反 CHECK
  UPDATE accounts SET balance = balance + 100000 WHERE name = '李四';
COMMIT;
-- 由于第一条违反约束，事务未提交，需手动回滚（或 psql 自动报错后退出事务）

-- ------------------------------------------------------------
-- 4. SAVEPOINT 局部回滚
-- ------------------------------------------------------------
BEGIN;
  UPDATE accounts SET balance = balance + 50 WHERE name = '张三';
  SAVEPOINT sp_after_add;
  UPDATE accounts SET balance = balance - 99999 WHERE name = '李四';  -- 可能触发 CHECK
  ROLLBACK TO SAVEPOINT sp_after_add;   -- 撤销 sp 之后的操作，保留 +50
  COMMIT;

SELECT * FROM accounts ORDER BY id;

-- ------------------------------------------------------------
-- 5. 查看当前事务状态
-- ------------------------------------------------------------
SELECT in_transaction FROM pg_catalog.pg_transaction_status();