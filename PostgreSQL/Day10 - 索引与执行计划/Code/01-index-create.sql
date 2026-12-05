-- ============================================================
-- 文件名称: 01-index-create.sql
-- 文件用途: Day10 各类索引创建
--           演示普通/唯一/多列/表达式/部分/覆盖索引
-- 执行方式: psql -U postgres -d mydb -f 01-index-create.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备一张较大的演示表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS products;

CREATE TABLE products (
  id         SERIAL PRIMARY KEY,
  sku        VARCHAR(30) NOT NULL,
  name       VARCHAR(100),
  city       VARCHAR(30),
  price      NUMERIC(10,2),
  status     VARCHAR(20),
  category   VARCHAR(30),
  created_at TIMESTAMP DEFAULT now()
);

-- 插入 5000 行演示数据
INSERT INTO products (sku, name, city, price, status, category, created_at)
SELECT
  'SKU-' || lpad(i::text, 6, '0'),
  '商品' || i,
  (ARRAY['北京','上海','广州','深圳'])[(random()*3+1)::int],
  round((random()*1000)::numeric, 2),
  (ARRAY['active','inactive'])[(random()*1+1)::int],
  (ARRAY['手机','电脑','配件','家电'])[(random()*3+1)::int],
  now() - (i * interval '1 minute')
FROM generate_series(1, 5000) AS i;

-- ------------------------------------------------------------
-- 1. 唯一索引（若 sku 不唯一，会报错）
-- ------------------------------------------------------------
CREATE UNIQUE INDEX IF NOT EXISTS idx_products_sku ON products(sku);

-- ------------------------------------------------------------
-- 2. 多列索引（city + price，最左前缀）
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_products_city_price
  ON products(city, price);

-- ------------------------------------------------------------
-- 3. 表达式索引：对函数结果建索引
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_products_lower_name
  ON products(lower(name));

-- ------------------------------------------------------------
-- 4. 部分索引：只索引 active 商品，体积小命中率高
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_products_active_price
  ON products(price) WHERE status = 'active';

-- ------------------------------------------------------------
-- 5. 覆盖索引（city+price，后文查询可 Index Only Scan）
-- ------------------------------------------------------------
-- （与 idx_products_city_price 重复即可满足覆盖，故注释，说明即可）
-- CREATE INDEX idx_products_city_price_cover ON products(city, price);

-- ------------------------------------------------------------
-- 6. 查看某表所有索引
-- ------------------------------------------------------------
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'products';

-- ------------------------------------------------------------
-- 7. 删除索引
-- ------------------------------------------------------------
DROP INDEX IF EXISTS idx_products_lower_name;

-- 演示结束，可留索引用于 02-explain.sql