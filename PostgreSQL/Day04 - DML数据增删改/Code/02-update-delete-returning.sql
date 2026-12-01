-- ============================================================
-- 文件名称: 02-update-delete-returning.sql
-- 文件用途: UPDATE / DELETE / RETURNING 演示
-- 执行方式: psql -U postgres -d mydb -f 02-update-delete-returning.sql
-- ============================================================

-- 用 Day04 练习一的 products 表（若不存在则重建）
DROP TABLE IF EXISTS products CASCADE;
CREATE TABLE products (
  id         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sku        TEXT NOT NULL UNIQUE,
  name       TEXT NOT NULL,
  price      NUMERIC(10,2) NOT NULL DEFAULT 0,
  stock      INT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO products (sku, name, price, stock) VALUES
  ('SKU-001', '机械键盘', 399.00, 50),
  ('SKU-002', '无线鼠标', 99.00, 200),
  ('SKU-003', '显示器',   1299.00, 30),
  ('SKU-004', '摄像头',   499.00, 60),
  ('SKU-005', '耳机',     299.00, 0);

-- ------------------------------------------------------------
-- 1. 条件 UPDATE
-- ------------------------------------------------------------
UPDATE products SET price = price * 0.9 WHERE sku = 'SKU-001';
-- 重置库存为 0 的商品加价（演示多条更新）
UPDATE products SET price = price + 10 WHERE stock = 0;

-- ------------------------------------------------------------
-- 2. UPDATE RETURNING（返回更新后的行）
-- ------------------------------------------------------------
UPDATE products SET stock = stock - 5 WHERE sku = 'SKU-002'
RETURNING id, sku, name, stock;

-- ------------------------------------------------------------
-- 3. 联动更新（用其它表驱动）
--    把所有缺货商品标记（此处无该列，演示用价格体现）
-- ------------------------------------------------------------
UPDATE products p SET price = price * 0.95
WHERE p.sku IN (SELECT sku FROM products WHERE stock = 0)
RETURNING sku, price;

-- ------------------------------------------------------------
-- 4. DELETE（带 WHERE）
-- ------------------------------------------------------------
DELETE FROM products WHERE sku = 'SKU-005';

-- ------------------------------------------------------------
-- 5. DELETE RETURNING（返回被删行）
-- ------------------------------------------------------------
DELETE FROM products WHERE price < 100
RETURNING id, sku, name, price;

-- ------------------------------------------------------------
-- 6. 查看最终结果
-- ------------------------------------------------------------
SELECT id, sku, name, price, stock FROM products ORDER BY id;

-- ------------------------------------------------------------
-- 7. TRUNCATE 清空（快，无 WHERE）
-- ------------------------------------------------------------
CREATE TEMP TABLE temp_x(id INT);
INSERT INTO temp_x VALUES (1),(2);
TRUNCATE TABLE temp_x;
SELECT count(*) AS trunc_after FROM temp_x;

-- ============================================================
-- UPDATE/DELETE/RETURNING 演示结束。
-- 提醒：UPDATE/DELETE 务必带 WHERE，避免全表误操作。
-- ============================================================