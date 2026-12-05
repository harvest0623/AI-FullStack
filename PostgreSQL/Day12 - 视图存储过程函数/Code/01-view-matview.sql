-- ============================================================
-- 文件名称: 01-view-matview.sql
-- 文件用途: Day12 视图与物化视图
--           演示普通视图、物化视图创建/查询/刷新/删除
-- 执行方式: psql -U postgres -d mydb -f 01-view-matview.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示数据
-- ------------------------------------------------------------
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id    SERIAL PRIMARY KEY,
  name  VARCHAR(50),
  city  VARCHAR(30),
  score NUMERIC(5,2)
);
INSERT INTO users (name, city, score) VALUES
  ('张三','北京',92),('李四','北京',76),
  ('王五','上海',58),('赵六','上海',88),('孙七','广州',80);

CREATE TABLE orders (
  id      SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  order_no VARCHAR(20),
  amount  NUMERIC(10,2)
);
INSERT INTO orders (user_id, order_no, amount) VALUES
  (1,'ORD-1',100),(1,'ORD-2',300),(2,'ORD-3',50),
  (4,'ORD-4',800),(4,'ORD-5',120),(2,'ORD-6',260);

-- ------------------------------------------------------------
-- 1. 创建普通视图：封装常用关联
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_orders_overview AS
SELECT u.id AS user_id, u.name AS user_name, u.city,
       o.order_no, o.amount
FROM users u
JOIN orders o ON o.user_id = u.id;

-- 使用视图
SELECT * FROM v_orders_overview ORDER BY amount DESC;

-- 视图可参与过滤
SELECT user_name, COUNT(*) AS order_cnt, SUM(amount) AS total
FROM v_orders_overview
GROUP BY user_name
ORDER BY total DESC;

-- ------------------------------------------------------------
-- 2. 物化视图：存盘提速
-- ------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_city_stats AS
SELECT city, COUNT(*) AS cnt, ROUND(AVG(score),2) AS avg_s
FROM users GROUP BY city;

-- 查询物化视图
SELECT * FROM mv_city_stats ORDER BY avg_s DESC;

-- ------------------------------------------------------------
-- 3. 刷新物化视图（更新存量数据）
-- ------------------------------------------------------------
-- 先改底层数据
UPDATE users SET score = score + 10 WHERE city = '北京';

-- 视图实时看到变化
SELECT * FROM v_orders_overview LIMIT 3;

-- 物化视图仍是旧数据（需要刷新）
SELECT * FROM mv_city_stats ORDER BY city;

-- 刷新（普通刷新会短暂锁表）
REFRESH MATERIALIZED VIEW mv_city_stats;
SELECT * FROM mv_city_stats ORDER BY city;   -- 现在看到新值

-- 并发刷新：需先建唯一索引（避免整表锁）
CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_city ON mv_city_stats(city);
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_city_stats;

-- ------------------------------------------------------------
-- 4. 用视图做「每用户最近订单」封装
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_recent_order AS
SELECT DISTINCT ON (user_id) user_id, user_name, order_no, amount
FROM v_orders_overview
ORDER BY user_id, amount DESC;

SELECT * FROM v_recent_order ORDER BY user_id;

-- ------------------------------------------------------------
-- 5. 删除视图与物化视图
-- ------------------------------------------------------------
-- 因脚本常重复执行，保留不删也可；这里注释以免中断
-- DROP VIEW IF EXISTS v_orders_overview;
-- DROP VIEW IF EXISTS v_recent_order;
-- DROP MATERIALIZED VIEW IF EXISTS mv_city_stats;