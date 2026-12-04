-- ============================================================
-- 文件名称: 01-aggregate-basic.sql
-- 文件用途: Day06 基础聚合与分组查询
--           演示聚合函数、GROUP BY、HAVING、多列分组
-- 执行方式: psql -U postgres -d mydb -f 01-aggregate-basic.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示环境：建表 + 造数据
--    若不存在 users 表则创建，并插入示例数据
-- ------------------------------------------------------------
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id     SERIAL PRIMARY KEY,
  name   VARCHAR(50) NOT NULL,
  city   VARCHAR(30),
  status VARCHAR(20) DEFAULT 'active',
  score  NUMERIC(5,2)
);

INSERT INTO users (name, city, status, score) VALUES
  ('张三', '北京', 'active',   92),
  ('李四', '北京', 'active',   76),
  ('王五', '上海', 'inactive', 58),
  ('赵六', '上海', 'active',   88),
  ('钱七', '深圳', 'active',   95),
  ('孙八', '深圳', 'inactive', NULL),
  ('周九', '广州', 'active',   45),
  ('吴十', '广州', 'active',   70);

-- ------------------------------------------------------------
-- 1. 聚合函数：作用于整表，返回一行
--    COUNT(*) 计行数含 NULL；COUNT(score) 只计非 NULL
-- ------------------------------------------------------------
SELECT
  COUNT(*)                       AS 总行数,
  COUNT(score)                   AS 非空score数,
  SUM(score)                     AS 总分,
  ROUND(AVG(score), 2)           AS 平均分,
  MIN(score)                     AS 最低分,
  MAX(score)                     AS 最高分,
  ROUND(STDDEV(score), 2)        AS 标准差
FROM users;

-- ------------------------------------------------------------
-- 2. 单列分组：按城市统计人数、平均分
--    非聚合列(city)必须出现在 GROUP BY 中
-- ------------------------------------------------------------
SELECT
  city,
  COUNT(*)                          AS 人数,
  ROUND(AVG(score), 2)              AS 平均分,
  MIN(score)                        AS 最低分,
  MAX(score)                        AS 最高分
FROM users
GROUP BY city
ORDER BY 人数 DESC;

-- ------------------------------------------------------------
-- 3. 多列分组：按 城市 + 状态 交叉统计
-- ------------------------------------------------------------
SELECT
  city,
  status,
  COUNT(*) AS cnt
FROM users
GROUP BY city, status
ORDER BY city, status;

-- ------------------------------------------------------------
-- 4. HAVING 过滤分组：只保留平均分 > 70 的城市
--    先 WHERE 过滤行(若需要)，再 GROUP BY，再 HAVING 筛组
-- ------------------------------------------------------------
SELECT
  city,
  COUNT(*)              AS 人数,
  ROUND(AVG(score), 2)  AS avg_score
FROM users
GROUP BY city
HAVING AVG(score) > 70
ORDER BY avg_score DESC;

-- ------------------------------------------------------------
-- 5. WHERE 配合 HAVING
--    先用 WHERE 只统计 active 用户，再按城市分组并过滤
-- ------------------------------------------------------------
SELECT
  city,
  COUNT(*)             AS active人数,
  ROUND(AVG(score),2)  AS avg_score
FROM users
WHERE status = 'active'          -- 先筛行
GROUP BY city
HAVING COUNT(*) >= 2             -- 再筛组
ORDER BY active人数 DESC;

-- ------------------------------------------------------------
-- 6. 错误示例演示（反例，故意注释掉）
--    name 不在 GROUP BY 中，SQL 非法，PostgreSQL 会报错
-- ------------------------------------------------------------
-- SELECT city, name, COUNT(*) FROM users GROUP BY city;  -- ❌ 非法

-- ------------------------------------------------------------
-- 7. GROUPING SETS / ROLLUP 多维小计
--    GROUPING SETS: 自定义多组小计集合
-- ------------------------------------------------------------
SELECT
  city,
  status,
  COUNT(*) AS cnt
FROM users
GROUP BY GROUPING SETS ((city), (city, status), ())
ORDER BY city NULLS LAST, status NULLS LAST;

-- ------------------------------------------------------------
-- 8. ROLLUP：递减层级小计（city → 小计 → 合计）
-- ------------------------------------------------------------
SELECT
  city,
  status,
  COUNT(*) AS cnt
FROM users
GROUP BY ROLLUP (city, status)
ORDER BY city NULLS LAST, status NULLS LAST;

-- 清理演示表（可选，保留则注释）
-- DROP TABLE IF EXISTS users;