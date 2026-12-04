-- ============================================================
-- 文件名称: 02-filter-array.sql
-- 文件用途: Day06 FILTER 条件聚合与数组/布尔聚合
--           演示 FILTER 子句、string_agg/array_agg、bool_and/or
-- 执行方式: psql -U postgres -d mydb -f 02-filter-array.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示环境：与 01 使用相同的 users 表
--    若尚未执行 01 脚本导致表不存在，则在此创建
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
-- 1. FILTER 条件聚合（PostgreSQL 特色）
--    在同一查询一次统计多个条件子集，无需多次子查询
-- ------------------------------------------------------------
SELECT
  COUNT(*)                                  AS total,
  COUNT(*) FILTER (WHERE score >= 75)       AS 良好以上,
  COUNT(*) FILTER (WHERE score >= 90)       AS 优秀,
  ROUND(AVG(score) FILTER (WHERE score IS NOT NULL), 1) AS 有效平均分,
  SUM(score) FILTER (WHERE status = 'active') AS active得分合计
FROM users;

-- ------------------------------------------------------------
-- 2. FILTER 与 GROUP BY 结合
--    每个分组内分别统计不同条件
-- ------------------------------------------------------------
SELECT
  city,
  COUNT(*)                                    AS 总人数,
  COUNT(*) FILTER (WHERE status = 'active')   AS active人数,
  COUNT(*) FILTER (WHERE score >= 85)         AS 高分人数,
  ROUND(AVG(score) FILTER (WHERE score IS NOT NULL), 1) AS 平均分
FROM users
GROUP BY city
ORDER BY 总人数 DESC;

-- ------------------------------------------------------------
-- 3. 字符串聚合 string_agg（类似 MySQL 的 GROUP_CONCAT）
-- ------------------------------------------------------------
SELECT
  city,
  string_agg(name, ', ')                 AS 成员串,
  string_agg(name, ', ' ORDER BY score DESC) AS 按分排序
FROM users
GROUP BY city;

-- ------------------------------------------------------------
-- 4. 数组聚合 array_agg
-- ------------------------------------------------------------
SELECT
  city,
  array_agg(name)                       AS members_array,
  array_agg(score ORDER BY score DESC)  AS scores_desc
FROM users
GROUP BY city;

-- ------------------------------------------------------------
-- 5. 布尔聚合 bool_and / bool_or
--    bool_and: 组内全部为真才为真
--    bool_or : 组内至少一个为真即为真
-- ------------------------------------------------------------
SELECT
  city,
  bool_and(status = 'active')    AS 全部active,
  bool_and(score IS NOT NULL)    AS 全部有分,
  bool_or(score >= 90)           AS 存在90分,
  bool_or(score >= 100)          AS 存在满分
FROM users
GROUP BY city;

-- ------------------------------------------------------------
-- 6. FILTER 与 bool/数组结合写报表
--    一步统计每个城市的人均分档
-- ------------------------------------------------------------
SELECT
  city,
  string_agg(name, ', ')                              AS 成员,
  COUNT(*) FILTER (WHERE score >= 85)                 AS 优等,
  COUNT(*) FILTER (WHERE score BETWEEN 60 AND 84)     AS 中等,
  COUNT(*) FILTER (WHERE score <  60 OR score IS NULL) AS 待提升
FROM users
GROUP BY city
ORDER BY 优等 DESC;

-- ------------------------------------------------------------
-- 7. COALESCE 兜底：无数据的聚合返回 NULL 时给默认值
-- ------------------------------------------------------------
SELECT
  COALESCE(SUM(score), 0)     AS 得分合计(无则0),
  COALESCE(AVG(score), 0)     AS 平均分(无则0)
FROM users
WHERE city = '不存在城市';      -- 空结果集演示兜底

-- 清理演示表（可选，保留则注释）
-- DROP TABLE IF EXISTS users;