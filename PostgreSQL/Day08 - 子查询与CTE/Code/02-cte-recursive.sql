-- ============================================================
-- 文件名称: 02-cte-recursive.sql
-- 文件用途: Day08 CTE 与递归查询
--           演示 WITH 命名单个/多个 CTE、WITH RECURSIVE 树形
--           与数字序列
-- 执行方式: psql -U postgres -d mydb -f 02-cte-recursive.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 建一张分类树表（典型层级结构）
-- ------------------------------------------------------------
DROP TABLE IF EXISTS category;

CREATE TABLE category (
  id        SERIAL PRIMARY KEY,
  name      VARCHAR(50) NOT NULL,
  parent_id INT REFERENCES category(id)   -- 指向自身，根节点为 NULL
);

INSERT INTO category (name, parent_id) VALUES
  ('电子产品', NULL),   -- 1 根
  ('数码配件', 1),      -- 2
  ('手机',     2),      -- 3
  ('耳机',     2),      -- 4
  ('家电',     NULL),   -- 5 根
  ('冰箱',     5),      -- 6
  ('空调',     5);      -- 7

-- ------------------------------------------------------------
-- 1. 基础 CTE：WIDTH
-- ------------------------------------------------------------
WITH city_stats AS (
  SELECT city, COUNT(*) AS cnt, AVG(score) AS avg_s
  FROM (VALUES ('北京', 92),('北京',76),('上海',58),('上海',88)) AS v(city, score)
  GROUP BY city
)
SELECT * FROM city_stats WHERE cnt > 1;

-- ------------------------------------------------------------
-- 2. 多个 CTE 串联（后一个可引用前一个）
-- ------------------------------------------------------------
WITH total AS (
  SELECT COUNT(*) AS n FROM category
),
children AS (
  SELECT parent_id, COUNT(*) AS cnt FROM category
  WHERE parent_id IS NOT NULL GROUP BY parent_id
)
SELECT c.id, c.name,
       COALESCE(ch.cnt, 0) AS child_count,
       t.n AS total_nodes
FROM category c
LEFT JOIN children ch ON ch.parent_id = c.id
CROSS JOIN total t
ORDER BY c.id;

-- ------------------------------------------------------------
-- 3. 递归 CTE：数字序列 1..10
-- ------------------------------------------------------------
WITH RECURSIVE seq(n) AS (
  SELECT 1                       -- 锚点
  UNION ALL
  SELECT n + 1 FROM seq WHERE n < 10   -- 递归项
)
SELECT n FROM seq;

-- ------------------------------------------------------------
-- 4. 递归 CTE：遍历分类树，输出层级深度与完整路径
-- ------------------------------------------------------------
WITH RECURSIVE cat_tree AS (
  -- 锚点：根节点
  SELECT id, name, parent_id, 1 AS depth, name::text AS path
  FROM category WHERE parent_id IS NULL
  UNION ALL
  -- 递归项：拼接子节点
  SELECT c.id, c.name, c.parent_id, t.depth + 1,
         t.path || ' > ' || c.name
  FROM category c
  JOIN cat_tree t ON c.parent_id = t.id
)
SELECT id, name, depth, path
FROM cat_tree
ORDER BY path;

-- ------------------------------------------------------------
-- 5. 递归 CTE：统计每个节点下的子孙数量（含自身）
-- ------------------------------------------------------------
WITH RECURSIVE sub AS (
  SELECT id, name, id AS root_id
  FROM category
  UNION ALL
  SELECT c.id, c.name, s.root_id
  FROM category c JOIN sub s ON c.parent_id = s.id
)
SELECT root_id, COUNT(*) AS subtree_size
FROM sub
GROUP BY root_id
ORDER BY root_id;

-- ------------------------------------------------------------
-- 6. 递归 CTE 加 LIMIT 防爆，导航到某一子树
--    如：从「电子产品」出发只看其子孙
-- ------------------------------------------------------------
WITH RECURSIVE sub AS (
  SELECT id, name, parent_id FROM category WHERE id = 1
  UNION ALL
  SELECT c.id, c.name, c.parent_id FROM category c
  JOIN sub s ON c.parent_id = s.id
)
SELECT id, name FROM sub ORDER BY id;