-- ============================================================
-- 文件名称: 02-lock-mvcc.sql
-- 文件用途: Day11 行级锁与 MVCC 演示
--           说明 FOR UPDATE / FOR SHARE / SKIP LOCKED 用法
--        ⚠️ 锁与可见性的并发效果需在多个 psql 会话观察，
--           本脚本内置单会话的示范 + 并发操作指引
-- 执行方式: psql -U postgres -d mydb -f 02-lock-mvcc.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS task_queue;

CREATE TABLE inventory (
  product_id SERIAL PRIMARY KEY,
  name    VARCHAR(50),
  qty     INT NOT NULL
);
INSERT INTO inventory (name, qty) VALUES
  ('手机', 10), ('电脑', 5), ('耳机', 20);

CREATE TABLE task_queue (
  id     SERIAL PRIMARY KEY,
  status VARCHAR(20) DEFAULT 'pending',
  info   TEXT
);
INSERT INTO task_queue (status, info) VALUES
  ('pending', '任务A'), ('pending', '任务B'), ('pending', '任务C'),
  ('processing', '任务D');

-- ------------------------------------------------------------
-- 1. FOR UPDATE 行锁（单会话演示流程）
--    在真实多会话中：另一会话对同行的 UPDATE 会被阻塞
-- ------------------------------------------------------------
BEGIN;
  -- 锁定 product_id=1 这一行
  SELECT * FROM inventory WHERE product_id = 1 FOR UPDATE;
  -- 在等待窗口内，另一会话: UPDATE inventory SET qty=0 WHERE product_id=1; 会阻塞
  UPDATE inventory SET qty = qty - 1 WHERE product_id = 1;
COMMIT;

-- ------------------------------------------------------------
-- 2. FOR SHARE 共享读锁：多个读者可同时持锁，写者被阻塞
-- ------------------------------------------------------------
BEGIN;
  SELECT * FROM inventory WHERE product_id = 2 FOR SHARE;
COMMIT;

-- ------------------------------------------------------------
-- 3. FOR UPDATE SKIP LOCKED：任务队列 worker 抢占
--    跳过已被其他会话锁定的行，避免重复处理
-- ------------------------------------------------------------
BEGIN;
  SELECT * FROM task_queue
  WHERE status = 'pending'
  ORDER BY id
  FOR UPDATE SKIP LOCKED
  LIMIT 1;
  -- 上面命中一行后，在同事务内处理它
  UPDATE task_queue
  SET status = 'processing'
  WHERE id = (SELECT id FROM task_queue WHERE status = 'pending'
              ORDER BY id LIMIT 1);
COMMIT;

-- ------------------------------------------------------------
-- 4. MVCC 事务可见性：快照读取
--    在会话 A 读取，会话 B 并发未提交修改时，A 看不到未提交数据
-- ------------------------------------------------------------
-- 下面这条 SELECT 展示当前快照内容
SELECT * FROM inventory ORDER BY product_id;

-- ------------------------------------------------------------
-- 5. 查看当前隔离级别
-- ------------------------------------------------------------
SHOW transaction_isolation;

-- 设置当前事务隔离级别为可重复读
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;
  SELECT * FROM task_queue ORDER BY id;
COMMIT;

-- ------------------------------------------------------------
-- 6. 死锁避免提示（脚本仅展示，不实际触发）
--    多会话异步双方都先锁 A 再锁 B，会导致死锁；PG 检测并回滚其一
-- ------------------------------------------------------------
-- 并发验证指引（在其他 psql 会话执行）：
--  会话A: BEGIN; SELECT * FROM inventory WHERE product_id=1 FOR UPDATE;
--  会话B: BEGIN; SELECT * FROM inventory WHERE product_id=2 FOR UPDATE;
--  会话A: SELECT * FROM inventory WHERE product_id=2 FOR UPDATE;  -- 阻塞
--  会话B: SELECT * FROM inventory WHERE product_id=1 FOR UPDATE;  -- 死锁

-- 清理演示表（可选）
-- DROP TABLE IF EXISTS inventory;
-- DROP TABLE IF EXISTS task_queue;