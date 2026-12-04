-- ============================================================
-- 文件名称: 02-self-lateral-union.sql
-- 文件用途: Day07 自连接、LATERAL 与集合运算
--           演示自连接、CROSS JOIN、UNION/EXCEPT/INTERSECT
-- 执行方式: psql -U postgres -d mydb -f 02-self-lateral-union.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示环境
-- ------------------------------------------------------------
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id    SERIAL PRIMARY KEY,
  name  VARCHAR(50) NOT NULL,
  city  VARCHAR(30),
  score NUMERIC(5,2)
);

CREATE TABLE orders (
  id      SERIAL PRIMARY KEY,
  user_id INT NOT NULL REFERENCES users(id),
  amount  NUMERIC(10,2)
);

INSERT INTO users (name, city, score) VALUES
  ('张三', '北京', 92), ('李四', '北京', 76),
  ('王五', '上海', 58), ('赵六', '上海', 88);

INSERT INTO orders (user_id, amount) VALUES
  (1, 100), (1, 300), (2, 50), (4, 800), (4, 120);

-- ------------------------------------------------------------
-- 1. 自连接：找同城但分数比我高的人
--    a 为基准，b 为对比对象
-- ------------------------------------------------------------
SELECT a.name AS 我, a.score AS 我分, b.name AS 比我高, b.score AS 他分
FROM users a
JOIN users b ON a.city = b.city AND b.score > a.score
ORDER BY a.city, a.score;

-- ------------------------------------------------------------
-- 2. 自连接：按城市内分数排名对比（保留最高者，NULL 显示）
-- ------------------------------------------------------------
SELECT a.name AS 我, a.city, a.score AS 我分, b.name AS 更高者
FROM users a
LEFT JOIN users b ON a.city = b.city AND b.score > a.score
ORDER BY a.city, a.score DESC;

-- ------------------------------------------------------------
-- 3. CROSS JOIN 交叉连接：小表中两两组合
-- ------------------------------------------------------------
SELECT a.name AS x, b.name AS y
FROM users a
CROSS JOIN users b
WHERE a.id < b.id        -- 只取无序对，避免重复
ORDER BY a.id, b.id;

-- ------------------------------------------------------------
-- 4. 集合运算：UNION / EXCEPT / INTERSECT
-- ------------------------------------------------------------
-- 两个内部结果集
-- A: 北京用户名字   B: 所有用户名字 的前两个字
SELECT name FROM users WHERE city = '北京'
UNION
SELECT name FROM users WHERE score >= 80;   -- 去重合并

-- UNION ALL：不去重
SELECT city FROM users
UNION ALL
SELECT city FROM users
ORDER BY city;

-- EXCEPT：在左不在右（北京中 score>=80 之外）
SELECT name FROM users WHERE city = '北京'
EXCEPT
SELECT name FROM users WHERE score >= 80;

-- INTERSECT：交集
SELECT name FROM users WHERE city = '北京'
INTERSECT
SELECT name FROM users WHERE score >= 80;

-- ------------------------------------------------------------
-- 5. LATERAL：每个用户取金额最大的 1 笔订单
--    若用户无订单，LEFT JOIN LATERAL + ON true 保留该用户
-- ------------------------------------------------------------
SELECT u.name, top.amount AS max_order
FROM users u
LEFT JOIN LATERAL (
  SELECT amount FROM orders o
  WHERE o.user_id = u.id
  ORDER BY amount DESC
  LIMIT 1
) top ON true
ORDER BY top.amount DESC NULLS LAST;

-- ------------------------------------------------------------
-- 6. LATERAL 用子查询别名列（每用户最近订单对应的用户）
-- ------------------------------------------------------------
SELECT u.name, t.amount
FROM users u
JOIN LATERAL (
  SELECT amount FROM orders o
  WHERE o.user_id = u.id
  ORDER BY o.id DESC
  LIMIT 1
) t ON true
ORDER BY u.name;