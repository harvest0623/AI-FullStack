-- ============================================================
-- 文件名称: 02-jsonb-array.sql
-- 文件用途: JSONB 与数组类型实操
--           创建含 JSONB/数组字段的表，练习访问与查询
-- 执行方式: psql -U postgres -d mydb -f 02-jsonb-array.sql
-- ============================================================

-- 清理旧表
DROP TABLE IF EXISTS user_profiles CASCADE;

-- ------------------------------------------------------------
-- 1. 创建含 JSONB 与数组字段的表
--    tags 用数组存多个标签；meta 用 JSONB 存灵活元数据
-- ------------------------------------------------------------
CREATE TABLE user_profiles (
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  username   TEXT NOT NULL UNIQUE,
  tags       TEXT[] NOT NULL DEFAULT '{}',
  meta       JSONB NOT NULL DEFAULT '{}'::jsonb,
  interests  TEXT[] DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 2. 插入数据（数组 ARRAY 构造；JSONB 用 ::jsonb 文本）
-- ------------------------------------------------------------
INSERT INTO user_profiles (username, tags, meta, interests) VALUES
 ( 'alice',
   ARRAY['ai', 'db'],
   '{"age": 30, "city": "北京", "admin": true, "skills": ["sql","python"]}'::jsonb,
   ARRAY['阅读', '编程'] ),
 ( 'bob',
   ARRAY['js', 'frontend'],
   '{"age": 25, "city": "上海", "admin": false, "skills": ["react","next"]}'::jsonb,
   ARRAY['足球'] ),
 ( 'carol',
   ARRAY['ai', 'nlp'],
   '{"age": 28, "city": "深圳", "admin": false, "skills": ["python","nlp"], "active": true}'::jsonb,
   '{}'::text[] );

-- ------------------------------------------------------------
-- 3. 数组访问与函数
-- ------------------------------------------------------------
SELECT username,
       tags[1] AS first_tag,                     -- 下标从 1 开始
       array_length(interests, 1) AS n_interests,
       'ai' = ANY(tags) AS tags_ai
FROM user_profiles
ORDER BY username;

-- 用 unnest 把数组拆成行
SELECT username, unnest(tags) AS tag
FROM user_profiles
ORDER BY username;

-- ------------------------------------------------------------
-- 4. JSONB 字段访问
-- ------------------------------------------------------------
SELECT username,
       meta->'age'      AS age_json,      -- 返回 JSON
       meta->>'city'    AS city_text,     -- 返回 text
       meta->'skills'->>0 AS skill0
FROM user_profiles;

-- ------------------------------------------------------------
-- 5. JSONB 条件查询：包含 @>
-- ------------------------------------------------------------
-- 查找 meta 中 admin=true 的用户
SELECT username FROM user_profiles
WHERE meta @> '{"admin": true}';

-- 查找有 active 键的用户
SELECT username FROM user_profiles
WHERE meta ? 'active';

-- 按文本字段相等过滤（->> 后比较）
SELECT username FROM user_profiles
WHERE meta ->> 'city' = '北京';

-- ------------------------------------------------------------
-- 6. 数组过滤：包含某标签
-- ------------------------------------------------------------
SELECT username FROM user_profiles
WHERE 'ai' = ANY(tags) OR 'ai' = ANY(interests);

-- ============================================================
-- JSONB 与数组实操结束。
-- 提示：较大 JSONB 表建议建 GIN 索引加速 @> 查询（Day10/14）。
-- ============================================================