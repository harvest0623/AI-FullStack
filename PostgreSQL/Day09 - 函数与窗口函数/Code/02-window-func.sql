-- ============================================================
-- 文件名称: 02-window-func.sql
-- 文件用途: Day09 窗口函数
--           演示排行、LAG/LEAD、累计求和、移动平均、NTILE
-- 执行方式: psql -U postgres -d mydb -f 02-window-func.sql
-- ============================================================

-- ------------------------------------------------------------
-- 0. 准备演示环境：销售流水表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS sales;

CREATE TABLE sales (
  id     SERIAL PRIMARY KEY,
  pdate  DATE NOT NULL,
  product VARCHAR(30) NOT NULL,
  amount NUMERIC(10,2)
);

INSERT INTO sales (pdate, product, amount) VALUES
  ('2024-01-05', '手机', 1000),
  ('2024-01-08', '手机', 1500),
  ('2024-01-10', '手机', 1200),
  ('2024-01-06', '电脑', 2000),
  ('2024-01-09', '电脑', 1800),
  ('2024-01-12', '电脑', 2200),
  ('2024-02-03', '手机', 1100),
  ('2024-02-07', '电脑', 2500);

-- ------------------------------------------------------------
-- 1. 排名窗口：ROW_NUMBER / RANK / DENSE_RANK 差异
-- ------------------------------------------------------------
SELECT product, amount,
  ROW_NUMBER() OVER (ORDER BY amount DESC)                   AS row_num,
  RANK()       OVER (ORDER BY amount DESC)                   AS rank_val,
  DENSE_RANK() OVER (ORDER BY amount DESC)                   AS dense_rank_val
FROM sales
ORDER BY amount DESC;

-- ------------------------------------------------------------
-- 2. 分区排名：每个商品的金额排名
-- ------------------------------------------------------------
SELECT product, amount,
  RANK() OVER (PARTITION BY product ORDER BY amount DESC)    AS product_rank
FROM sales
ORDER BY product, product_rank;

-- ------------------------------------------------------------
-- 3. LAG / LEAD：与前一天金额对比（环比）
-- ------------------------------------------------------------
SELECT pdate, product, amount,
  LAG(amount)  OVER (ORDER BY pdate)                     AS prev_amount,
  amount - LAG(amount) OVER (ORDER BY pdate)             AS diff,
  LEAD(amount) OVER (ORDER BY pdate)                     AS next_amount
FROM sales
ORDER BY pdate;

-- ------------------------------------------------------------
-- 4. LAG 分区环比：每个商品内的环比
-- ------------------------------------------------------------
SELECT pdate, product, amount,
  LAG(amount) OVER (PARTITION BY product ORDER BY pdate) AS prev_amount,
  ROUND(
    (amount - LAG(amount) OVER (PARTITION BY product ORDER BY pdate))
    / NULLIF(LAG(amount) OVER (PARTITION BY product ORDER BY pdate), 0) * 100, 1
  ) || '%' AS 环比
FROM sales
ORDER BY product, pdate;

-- ------------------------------------------------------------
-- 5. 累计求和（默认帧：起点到当前行）
-- ------------------------------------------------------------
SELECT pdate, amount,
  SUM(amount) OVER (ORDER BY pdate) AS 累计金额
FROM sales
ORDER BY pdate;

-- ------------------------------------------------------------
-- 6. 分区累计：每个商品内的累计
-- ------------------------------------------------------------
SELECT pdate, product, amount,
  SUM(amount) OVER (PARTITION BY product ORDER BY pdate) AS 商品累计
FROM sales
ORDER BY product, pdate;

-- ------------------------------------------------------------
-- 7. 移动平均（帧：前2行 + 当前行 = 3 日移动平均）
-- ------------------------------------------------------------
SELECT pdate, product, amount,
  ROUND(AVG(amount) OVER (
    ORDER BY pdate ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
  ), 2) AS moving_avg_3
FROM sales
ORDER BY pdate;

-- ------------------------------------------------------------
-- 8. NTILE 分桶：等分为 4 段
-- ------------------------------------------------------------
SELECT product, amount,
  NTILE(4) OVER (ORDER BY amount) AS bucket
FROM sales
ORDER BY amount;

-- ------------------------------------------------------------
-- 9. 占比：占总金额的百分比（帧为全分区）
-- ------------------------------------------------------------
SELECT pdate, amount,
  ROUND(
    100 * amount / SUM(amount) OVER (
      ORDER BY pdate ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ), 2) || '%' AS 占比
FROM sales
ORDER BY pdate;

-- ------------------------------------------------------------
-- 10. 聚合窗口 + CTE：每个商品内先求累计，再取累计最高
-- ------------------------------------------------------------
WITH cum AS (
  SELECT pdate, product, amount,
    SUM(amount) OVER (PARTITION BY product ORDER BY pdate) AS cum_amount
  FROM sales
)
SELECT * FROM cum ORDER BY product, pdate;