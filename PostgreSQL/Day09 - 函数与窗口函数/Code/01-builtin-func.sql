-- ============================================================
-- 文件名称: 01-builtin-func.sql
-- 文件用途: Day09 常用内置函数
--           演示字符串/日期/数值/类型转换函数
-- 执行方式: psql -U postgres -d mydb -f 01-builtin-func.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 字符串函数
-- ------------------------------------------------------------
SELECT
  concat('Hello', ' ', 'World')            AS 连接,
  upper('hello')                           AS 大写,
  lower('HeLLo')                           AS 小写,
  initcap('hello world')                   AS 首字母大写,
  length('hello')                          AS 长度,
  char_length('中国')                      AS 中文字符数,
  substring('hello from pg' from 7 for 2)  AS 子串,
  substr('hello', 2, 3)                    AS 子串2,
  replace('a-b-c', '-', '::')              AS 替换,
  split_part('a,b,c', ',', 2)              AS 取第2段,
  trim('  hi  ')                           AS 去空格,
  lpad('7', 3, '0')                        AS 补零,
  position('ell' in 'hello')               AS 子串位置;

-- ------------------------------------------------------------
-- 2. 日期时间函数
-- ------------------------------------------------------------
SELECT
  now()                                AS 当前时刻,
  CURRENT_DATE                         AS 今天,
  CURRENT_TIMESTAMP                    AS 当前时间戳,
  date_trunc('month', now())           AS 本月1号,
  date_trunc('year', now())            AS 今年1月1日,
  EXTRACT(YEAR  FROM now())            AS 年,
  EXTRACT(MONTH FROM now())            AS 月,
  EXTRACT(DAY   FROM now())            AS 日,
  EXTRACT(DOW   FROM now())            AS 星期几(0=周日),
  to_char(now(), 'YYYY-MM-DD HH24:MI:SS') AS 格式化,
  to_char(CURRENT_DATE, 'Day')         AS 星期名;

-- 时间运算与间隔
SELECT
  now() + INTERVAL '1 day'    AS 明天同一时刻,
  now() - INTERVAL '3 hours'  AS 3小时前,
  age('2020-01-01')           AS 距2020年初的间隔,
  age(CURRENT_DATE, '2000-06-15') AS 出生天数;

-- 用年龄函数
SELECT EXTRACT(YEAR FROM age('2000-06-15')) AS 年龄;

-- ------------------------------------------------------------
-- 3. 数值函数
-- ------------------------------------------------------------
SELECT
  round(3.14159, 2) AS 四舍五入,
  ceil(3.2)         AS 向上取整,
  floor(3.8)        AS 向下取整,
  power(2, 10)      AS 2的10次方,
  mod(17, 5)        AS 17除5余数,
  abs(-42)          AS 绝对值,
  least(3, 1, 4, 1) AS 最小值,
  greatest(3,1,4,1) AS 最大值,
  random()          AS 随机数;

-- 随机整数
SELECT floor(random() * 100 + 1)::int AS 1到100随机整数;

-- ------------------------------------------------------------
-- 4. 类型转换（:: 快捷强制转换）
-- ------------------------------------------------------------
SELECT
  '42'::int                    AS 字符串转整数,
  '3.99'::numeric              AS 字符串转数值,
  '2024-01-15'::date           AS 字符串转日期,
  12.7::int                    AS 数值截断转整数,
  round(12.5)::int             AS 四舍五入成整数,
  100::text                    AS 数值转文本,
  true::int                    AS 布尔转整数(1/0),
  ARRAY[1,2,3]::text           AS 数组转文本;

-- ------------------------------------------------------------
-- 5. 条件与 NULL 函数
-- ------------------------------------------------------------
SELECT
  COALESCE(NULL, NULL, '兜底值')     AS coalesce,
  NULLIF(1, 1)                        AS nullif相同返回NULL,
  NULLIF(1, 2)                        AS nullif不同返回1;
  -- 注：NULLIF(1,1) 返回 NULL，用于避免除以零