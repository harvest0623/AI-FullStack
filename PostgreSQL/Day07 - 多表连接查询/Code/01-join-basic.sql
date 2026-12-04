-- ============================================================
-- 文件名称: 01-join-basic.sql
-- 文件用途: Day07 各类 JOIN 连接
--           演示 INNER/LEFT/RIGHT/FULL JOIN 与 USING
-- 执行方式: psql -U postgres -d mydb -f 01-join-basic.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示环境：users + orders 表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id   SERIAL PRIMARY KEY,
  name VARCHAR(50) NOT NULL,
  city VARCHAR(30)
);

CREATE TABLE orders (
  id       SERIAL PRIMARY KEY,
  user_id  INT NOT NULL,
  order_no VARCHAR(20),   -- 注意：使用唯一字段便于演示 USING
  amount   NUMERIC(10,2)
);

INSERT INTO users (name, city) VALUES
  ('张三', '北京'), ('李四', '北京'), ('王五', '上海');

INSERT INTO orders (user_id, order_no, amount) VALUES
  (1, 'ORD-1001', 99.00),
  (1, 'ORD-1002', 199.00),
  (2, 'ORD-1003', 50.50),
  (99, 'ORD-1999', 888.00);   -- user_id=99 无对应用户，用于演示外连接

-- ------------------------------------------------------------
-- 1. INNER JOIN：只返回匹配行（王五无订单、user99无用户都不出现）
-- ------------------------------------------------------------
SELECT u.id AS user_id, u.name, o.order_no, o.amount
FROM users u
JOIN orders o ON o.user_id = u.id
ORDER BY u.id;

-- ------------------------------------------------------------
-- 2. LEFT JOIN：全部用户保留，王五的订单列为 NULL
-- ------------------------------------------------------------
SELECT u.id AS user_id, u.name, o.order_no, o.amount
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
ORDER BY u.id;

-- ------------------------------------------------------------
-- 3. RIGHT JOIN：全部订单保留，user_id=99 的用户名为 NULL
-- ------------------------------------------------------------
SELECT u.name, o.order_no, o.amount
FROM users u
RIGHT JOIN orders o ON o.user_id = u.id
ORDER BY o.id;

-- ------------------------------------------------------------
-- 4. FULL JOIN：两侧都保留，不匹配补 NULL
-- ------------------------------------------------------------
SELECT u.id AS user_id, u.name, o.order_no, o.amount
FROM users u
FULL JOIN orders o ON o.user_id = u.id
ORDER BY u.id NULLS LAST, o.id;

-- ------------------------------------------------------------
-- 5. USING：连接列同名且名称相同（此处用 id 做演示表）
--    为展示 USING，临时用 id 连接一张订单别名表
-- ------------------------------------------------------------
SELECT u.id, u.name, o.amount
FROM users u
JOIN orders o USING (id);      -- 若 id 同名，结果里只保留一个 id

-- 补：USING 用 user_id 无法直接演示，改为手写同名列示例
SELECT u.id AS user_id, u.name, o.order_no
FROM users u
JOIN orders o USING (user_id);  -- 只有当两表都有 user_id 列才是合法 USING

-- ------------------------------------------------------------
-- 6. LEFT JOIN + ON 内条件（正确） vs WHERE（降级陷阱）
-- ------------------------------------------------------------
-- 正确：ON 里过滤，仍保留所有用户
SELECT u.name, o.amount
FROM users u
LEFT JOIN orders o ON o.user_id = u.id AND o.amount > 100;

-- 陷阱：WHERE 过滤 amount 会让 LEFT 退化成 INNER（王五被丢弃）
-- SELECT u.name, o.amount
-- FROM users u
-- LEFT JOIN orders o ON o.user_id = u.id
-- WHERE o.amount > 100;    -- ❌ 注释演示

-- ------------------------------------------------------------
-- 7. USING 正确演示：给 orders 增加一个同名连接列
-- ------------------------------------------------------------
ALTER TABLE orders ADD COLUMN owner_name VARCHAR(50);
UPDATE orders SET owner_name = u.name FROM users u WHERE u.id = orders.user_id;

SELECT u.name, o.order_no, o.amount
FROM users u
JOIN orders o USING (name);    -- name 已同名，用 USING 简化