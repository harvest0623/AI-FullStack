-- ============================================================
-- 文件名称: 02-function-trigger.sql
-- 文件用途: Day12 函数、存储过程与触发器
--           演示 SQL 函数、PL/pgSQL 函数、存储过程、触发器
-- 执行方式: psql -U postgres -d mydb -f 02-function-trigger.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS audit_log;

CREATE TABLE products (
  id    SERIAL PRIMARY KEY,
  name  VARCHAR(50),
  price NUMERIC(10,2),
  qty   INT
);
INSERT INTO products (name, price, qty) VALUES
  ('手机', 3000, 10), ('电脑', 5000, 5), ('耳机', 200, 30);

-- 审计日志表
CREATE TABLE audit_log (
  id      SERIAL PRIMARY KEY,
  tbl     TEXT,
  action  TEXT,
  old_qty INT,
  new_qty INT,
  ts      TIMESTAMPTZ DEFAULT now()
);

-- ------------------------------------------------------------
-- 1. SQL 语言函数（LANGUAGE sql）
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION add_tax(price numeric, rate numeric)
RETURNS numeric AS $$
  SELECT price * (1 + rate);
$$ LANGUAGE sql IMMUTABLE;

SELECT name, add_tax(price, 0.06) AS 含税价 FROM products;

-- ------------------------------------------------------------
-- 2. PL/pgSQL 函数：分支逻辑
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION qty_level(qty int)
RETURNS text AS $$
DECLARE
  level text;
BEGIN
  IF qty >= 20 THEN
    level := '充裕';
  ELSIF qty >= 5 THEN
    level := '正常';
  ELSE
    level := '告急';
  END IF;
  RETURN level;
END;
$$ LANGUAGE plpgsql;

SELECT name, qty, qty_level(qty) AS 库存等级 FROM products;

-- ---------------------------------------------------------------
-- 3. 存储过程 PROCEDURE：批量处理（用 CALL 调用）
-- ---------------------------------------------------------------
CREATE OR REPLACE PROCEDURE update_prices(rate numeric)
AS $$
BEGIN
  UPDATE products SET price = price * rate;
END;
$$ LANGUAGE plpgsql;

CALL update_prices(1.05);   -- 全部涨价 5%
SELECT name, price FROM products;

-- ------------------------------------------------------------
-- 4. 触发器函数：修改前自动审计（BEFORE UPDATE）
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_audit_qty() RETURNS trigger AS $$
BEGIN
  INSERT INTO audit_log(tbl, action, old_qty, new_qty)
  VALUES (TG_TABLE_NAME, TG_OP, OLD.qty, NEW.qty);
  RETURN NEW;   -- 放行修改
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_products_qty_audit
BEFORE UPDATE OF qty ON products
FOR EACH ROW EXECUTE FUNCTION trg_audit_qty();

-- 触发更新
UPDATE products SET qty = 12 WHERE name = '手机';
UPDATE products SET qty = 2 WHERE name = '电脑';

-- 查看审计日志
SELECT id, tbl, action, old_qty, new_qty, ts FROM audit_log ORDER BY id;

-- ------------------------------------------------------------
-- 5. 删除触发器等（注释，避免重复执行中断）
-- ------------------------------------------------------------
-- DROP TRIGGER IF EXISTS trg_products_qty_audit ON products;
-- DROP FUNCTION IF EXISTS trg_audit_qty();
-- DROP PROCEDURE IF EXISTS update_prices(numeric);
-- DROP FUNCTION IF EXISTS qty_level(int);
-- DROP FUNCTION IF EXISTS add_tax(numeric, numeric);