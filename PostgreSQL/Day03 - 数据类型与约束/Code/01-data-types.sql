-- ============================================================
-- 文件名称: 01-data-types.sql
-- 文件用途: 数据类型大全演示
--           数值/字符串/日期/布尔/数组/JSON/特色类型
-- 执行方式: psql -U postgres -d mydb -f 01-data-types.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 数值类型
-- ------------------------------------------------------------
SELECT
  1::smallint AS small,
  100000::integer AS int,
  10000000000::bigint AS big,
  123.456::numeric(10,2) AS precise_money,
  10::numeric / 4 AS exact_div,
  1::real / 3 AS approx_float;

-- ------------------------------------------------------------
-- 2. 字符串类型
-- ------------------------------------------------------------
SELECT
  'hello'::varchar(10) AS var_char,
  '自由文本'::text AS text_val,
  'it''s' AS escaped_quote,
  E'any\nnext' AS with_newline;

-- ------------------------------------------------------------
-- 3. 日期时间类型
-- ------------------------------------------------------------
SELECT
  CURRENT_DATE AS today,
  LOCALTIME AS now_time,
  now() AS now_ts,                     -- TIMESTAMPTZ
  (now() + INTERVAL '2 days') AS later,
  (now() - INTERVAL '1 hour') AS earlier,
  age(TIMESTAMP '1995-05-20', CURRENT_DATE) IS NOT NULL AS has_age;

-- INTERVAL 运算
SELECT INTERVAL '1 day' + INTERVAL '6 hours' AS sum_interval;

-- ------------------------------------------------------------
-- 4. 布尔类型与三值逻辑
-- ------------------------------------------------------------
SELECT
  TRUE AS t,
  FALSE AS f,
  (NULL = NULL) AS null_eq_null,     -- NULL（不是 true）
  (NULL IS NULL) AS null_is_null,    -- true
  'yes'::boolean AS yes_bool;        -- 文本转布尔

-- ------------------------------------------------------------
-- 5. 数组类型
-- ------------------------------------------------------------
SELECT
  ARRAY[1, 2, 3] AS int_arr,
  array_length(ARRAY['a','b','c'], 1) AS arr_len,
  cardinality(ARRAY[1,2,3,4]) AS card,
  (ARRAY[1,2,3])[1] AS first_elem,          -- 下标从 1 开始
  2 = ANY(ARRAY[1,2,3]) AS contains_2,
  unnest(ARRAY['x','y','z']) AS each_elem;  -- 拆成多行

-- ------------------------------------------------------------
-- 6. JSON 与 JSONB
-- ------------------------------------------------------------
SELECT
  '{"a": 1, "b": [true, "hi"]}'::json AS json_val,
  '{"a": 1, "b": [true, "hi"]}'::jsonb AS jsonb_val;

-- 访问字段
SELECT
  '{"name":"张三","skills":["sql","pg"]}'::jsonb
      ->> 'name' AS name_text,
  '{"name":"张三","skills":["sql","pg"]}'::jsonb
      -> 'skills' AS skills_json;

-- ------------------------------------------------------------
-- 7. 特色类型
-- ------------------------------------------------------------
SELECT
  gen_random_uuid() AS uuid_val,
  '[2024-01-01, 2024-01-31)'::tsrange AS jan_range,
  '192.168.1.1'::inet AS ip;

-- ============================================================
-- 数据类型演示结束。
-- 提示：本文件含 RETURNING 等后续 Day 内容留待专门章节。
-- ============================================================