-- ============================================================
-- 文件名称: 02-order-paging-case.sql
-- 文件用途: 排序/分页/去重/CASE/NULL 处理演示
-- 执行方式: psql -U postgres -d mydb -f 02-order-paging-case.sql
-- ============================================================

-- 准备演示表
DROP TABLE IF EXISTS users CASCADE;
CREATE TABLE users (
  id         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name       TEXT NOT NULL,
  city       TEXT,
  status     TEXT NOT NULL DEFAULT 'active',
  score      INT
);
INSERT INTO users (name, city, status, score) VALUES
  ('张三', '北京', 'active', 90),
  ('李四', '北京', 'active', 75),
  ('王五', '上海', 'pending', 88),
  ('赵六', '上海', 'disabled', NULL),
  ('钱七', NULL, 'active', 60),
  ('孙八', '广州', 'active', 95);

-- ------------------------------------------------------------
-- 1. 排序 ORDER BY
-- ------------------------------------------------------------
SELECT name, score FROM users ORDER BY score DESC;

-- 多列排序：先城市，再分数降序
SELECT name, city, score FROM users ORDER BY city, score DESC;

-- NULL LAST 控制空值位置
SELECT name, city FROM users ORDER BY city NULLS LAST;

-- ------------------------------------------------------------
-- 2. 分页 LIMIT / OFFSET
-- ------------------------------------------------------------
SELECT name, score FROM users ORDER BY score DESC LIMIT 3;              -- 前 3
SELECT name, score FROM users ORDER BY score DESC LIMIT 2 OFFSET 2;     -- 第 3~4

-- ------------------------------------------------------------
-- 3. DISTINCT 去重
-- ------------------------------------------------------------
SELECT DISTINCT city FROM users;

-- DISTINCT ON：每周一个 city 取分数最高的人
SELECT DISTINCT ON (city) city, name, score
FROM users
ORDER BY city, score DESC;

-- ------------------------------------------------------------
-- 4. CASE 表达式（分支分级）
-- ------------------------------------------------------------
SELECT name,
       score,
       CASE
         WHEN score >= 90 THEN '优秀'
         WHEN score >= 75 THEN '良好'
         WHEN score >= 60 THEN '及格'
         ELSE '不及格/无成绩'
       END AS grade
FROM users;

-- ------------------------------------------------------------
-- 5. COALESCE / NULLIF
-- ------------------------------------------------------------
SELECT name,
       COALESCE(city, '未知城市') AS city_filled,
       COALESCE(score, 0)::int AS score_filled
FROM users;

-- NULLIF 防除零
SELECT name,
       score,
       score / NULLIF(score, 0) AS score_over_score
FROM users;

-- ------------------------------------------------------------
-- 6. IS DISTINCT FROM（NULL 参与的比较）
-- ------------------------------------------------------------
-- 分数不为 60 的记录（NULL 也算「不同」）
SELECT name, score FROM users WHERE score IS DISTINCT FROM 60;

-- ============================================================
-- 排序/分页/CASE/NULL 演示结束。
-- END
-- ============================================================