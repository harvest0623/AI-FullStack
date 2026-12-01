-- ============================================================
-- 文件名称: 01-insert-upsert.sql
-- 文件用途: INSERT 与 ON CONFLICT UPSERT 演示
-- 执行方式: psql -U postgres -d mydb -f 01-insert-upsert.sql
-- ============================================================

-- 准备基础表（沿用 Day02 建表，若无则此处简化创建）
DROP TABLE IF EXISTS products CASCADE;
CREATE TABLE products (
  id         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sku        TEXT NOT NULL UNIQUE,
  name       TEXT NOT NULL,
  price      NUMERIC(10,2) NOT NULL DEFAULT 0,
  stock      INT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 1. 单行插入
-- ------------------------------------------------------------
INSERT INTO products (sku, name, price, stock)
VALUES ('SKU-001', '机械键盘', 399.00, 50);

-- ------------------------------------------------------------
-- 2. 多行插入
-- ------------------------------------------------------------
INSERT INTO products (sku, name, price, stock) VALUES
  ('SKU-002', '无线鼠标', 99.00, 200),
  ('SKU-003', '显示器',   1299.00, 30),
  ('SKU-004', '摄像头',   499.00, 60);

-- ------------------------------------------------------------
-- 3. INSERT .. SELECT（从查询结果插入）
-- ------------------------------------------------------------
-- 先建一张打折表
CREATE TEMP TABLE discounted(sku TEXT, old_price NUMERIC);
INSERT INTO discounted VALUES ('SKU-001', 399.00), ('SKU-002', 99.00);

-- 把打折信息作为历史插入另一张表（示例：这里插入到临时归档）
CREATE TEMP TABLE price_history(sku TEXT, price_before NUMERIC);
INSERT INTO price_history (sku, price_before)
SELECT sku, old_price FROM discounted;

SELECT * FROM price_history;

-- ------------------------------------------------------------
-- 4. ON CONFLICT DO NOTHING（冲突忽略）
-- ------------------------------------------------------------
INSERT INTO products (sku, name, price, stock)
VALUES ('SKU-001', '冲突测试', 1, 1)
ON CONFLICT (sku) DO NOTHING;

-- ------------------------------------------------------------
-- 5. ON CONFLICT DO UPDATE（UPSERT：冲突则更新）
--    用 EXCLUDED 引用待插入的值
-- ------------------------------------------------------------
INSERT INTO products (sku, name, price, stock)
VALUES ('SKU-001', '机械键盘(新版)', 419.00, 88)
ON CONFLICT (sku) DO UPDATE SET
  price      = EXCLUDED.price,       -- 用新价格
  name       = EXCLUDED.name,        -- 用新名称
  stock      = products.stock + EXCLUDED.stock,  -- 库存累加
  updated_at = now();

-- ------------------------------------------------------------
-- 6. 查看 UPSERT 后的结果
-- ------------------------------------------------------------
SELECT sku, name, price, stock FROM products ORDER BY sku;

-- ============================================================
-- INSERT / UPSERT 演示结束。
-- ON CONFLICT 需有唯一约束或主键列；EXCLUDED 引用待插入行。
-- ============================================================