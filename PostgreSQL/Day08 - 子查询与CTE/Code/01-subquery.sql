-- ============================================================
-- 文件名称: 01-subquery.sql
-- 文件用途: Day08 子查询
--           演示标量子查询、WHERE 子查询、IN/EXISTS/ANY/ALL、
--           FROM 派生表、相关子查询
-- 执行方式: psql -U postgres -d mydb -f 01-subquery.sql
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
  uid     INT NOT NULL REFERENCES users(id),
  amount  NUMERIC(10,2)
);

INSERT INTO users (name, city, score) VALUES
  ('张三', '北京', 92), ('李四', '北京', 76),
  ('王五', '上海', 58), ('赵六', '上海', 88);

INSERT INTO orders (uid, amount) VALUES
  (1, 100), (1, 300), (2, 50), (4, 800), (4, 120);

-- ------------------------------------------------------------
-- 1. 标量子查询（SELECT 投影中返回单值）
-- ------------------------------------------------------------
SELECT
  name,
  score,
  (SELECT AVG(score) FROM users) AS avg_score,
  score - (SELECT AVG(score) FROM users) AS diff
FROM users;

-- ------------------------------------------------------------
-- 2. WHERE 标量子查询：高于平均分的人
-- ------------------------------------------------------------
SELECT name, score
FROM users
WHERE score > (SELECT AVG(score) FROM users)
ORDER BY score DESC;

-- ------------------------------------------------------------
-- 3. IN 子查询：有订单的用户
-- ------------------------------------------------------------
SELECT u.name
FROM users u
WHERE u.id IN (SELECT uid FROM orders)
ORDER BY u.name;

-- ------------------------------------------------------------
-- 4. EXISTS 相关子查询：有订单的用户（语义等价 IN）
-- ------------------------------------------------------------
SELECT u.name
FROM users u
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.uid = u.id)
ORDER BY u.name;

-- ------------------------------------------------------------
-- 5. ANY / ALL：与集合比较
-- ------------------------------------------------------------
-- 分数大于任一订单金额对应的……这里以订单金额集合为例
SELECT name, score
FROM users
WHERE score > ANY (SELECT amount FROM orders)     -- 大于任意一个订单金额

-- ALL：大于所有订单金额才保留
SELECT name, score
FROM users
WHERE score > ALL (SELECT amount FROM orders);    -- 需比最高订单还高

-- ------------------------------------------------------------
-- 6. FROM 派生表：把子查询当表用，必须起别名
-- ------------------------------------------------------------
SELECT city, cnt
FROM (
  SELECT city, COUNT(*) AS cnt, AVG(score) AS avg_s
  FROM users GROUP BY city
) AS t
WHERE cnt >= 2;

-- ------------------------------------------------------------
-- 7. 相关子查询：每人分数在城市内的排名（配合子查询）
-- ------------------------------------------------------------
SELECT u1.name, u1.city, u1.score,
       (SELECT COUNT(*) FROM users u2
        WHERE u2.city = u1.city AND u2.score >= u1.score) AS city_rank
FROM users u1
ORDER BY u1.city, city_rank;

-- ------------------------------------------------------------
-- 8. 非相关子查询在 HAVING/聚合中的使用
-- ------------------------------------------------------------
SELECT city, AVG(score) AS avg_s
FROM users
GROUP BY city
HAVING AVG(score) > (SELECT AVG(score) FROM users);   -- 高于全局平均的城市