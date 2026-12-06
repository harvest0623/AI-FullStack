-- ============================================================
-- 文件名称: 01-jsonb-gin.sql
-- 文件用途: Day14 JSONB 与 GIN 索引
--           演示 JSONB 建表、插入、查询、包含/路径操作、GIN 索引
-- 执行方式: psql -U postgres -d mydb -f 01-jsonb-gin.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 建 JSONB 表并插入
-- ------------------------------------------------------------
DROP TABLE IF EXISTS profiles;

CREATE TABLE profiles (
  id       SERIAL PRIMARY KEY,
  username TEXT,
  meta     JSONB NOT NULL DEFAULT '{}'
);

INSERT INTO profiles (username, meta) VALUES
  ('alice', '{"age":30, "city":"北京", "tags":["ai","db"], "vip":true}'),
  ('bob',   '{"age":25, "city":"上海", "tags":["web"],   "vip":false}'),
  ('carol', '{"age":28, "city":"深圳", "tags":["ai","ml"],"vip":true}');

-- ------------------------------------------------------------
-- 2. 基础操作符：-> 返回 JSON，->> 返回文本
-- ------------------------------------------------------------
SELECT username, meta->'city' AS city_json, meta->>'city' AS city_text
FROM profiles;

-- 嵌套取数：路径
SELECT username, meta #> '{tags}' AS tags_arr, meta #>> '{age}' AS age_str
FROM profiles;

-- ------------------------------------------------------------
-- 3. 查询过滤：键值 / 存在性
-- ------------------------------------------------------------
-- 等值文本比较
SELECT username FROM profiles WHERE meta->>'city' = '北京';

-- 数值比较（需要类型转换）
SELECT username FROM profiles WHERE (meta->>'age')::int > 27;

-- 包含：对象整体匹配
SELECT username FROM profiles WHERE meta @> '{"vip": true}';

-- 数组内存在元素
SELECT username FROM profiles WHERE meta -> 'tags' ? 'ai';

-- 存在某个键
SELECT username FROM profiles WHERE meta ? 'city';

-- ------------------------------------------------------------
-- 4. 修改 JSONB（jsonb_set）
-- ------------------------------------------------------------
UPDATE profiles
SET meta = jsonb_set(meta, '{age}', '27'::jsonb)
WHERE username = 'bob';

-- 追加数组元素
UPDATE profiles
SET meta = jsonb_set(meta, '{tags}', (meta->'tags') || '["sql"]'::jsonb)
WHERE username = 'bob';

SELECT username, meta FROM profiles WHERE username = 'bob';

-- ------------------------------------------------------------
-- 5. GIN 索引：加速 @> / ? 等 JSONB 查询
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_meta_gin ON profiles USING GIN (meta);

-- 查看索引
SELECT indexname, indexdef FROM pg_indexes WHERE tablename='profiles';

-- 用 EXPLAIN 看是否走索引（数据量小可能 Seq Scan，属正常）
EXPLAIN (ANALYZE, COSTS OFF) SELECT username FROM profiles WHERE meta @> '{"vip":true}';

-- ------------------------------------------------------------
-- 6. jsonb 统计函数：返回对象键
-- ------------------------------------------------------------
SELECT username, jsonb_object_keys(meta) AS key_name
FROM profiles ORDER BY username;