# Day09 - 函数与窗口函数

> 本章节掌握 PostgreSQL 的常用内置函数与强大的窗口函数。掌握字符串/日期/数值函数，重点学习窗口函数 `OVER (PARTITION BY ... ORDER BY ...)` 实现排行、累计、分区统计，这是数据与报表分析的核心武器。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 内置函数概览](#21-内置函数概览)
  - [2.2 字符串函数](#22-字符串函数)
  - [2.3 日期时间函数](#23-日期时间函数)
  - [2.4 数值与类型函数](#24-数值与类型函数)
  - [2.5 窗口函数入门](#25-窗口函数入门)
  - [2.6 排名窗口 ROW_NUMBER/RANK/DENSE_RANK](#26-排名窗口-rownumberrankdense_rank)
  - [2.7 偏移窗口 LAG/LEAD/NTILE](#27-偏移窗口-lagleadntile)
  - [2.8 聚合窗口函数](#28-聚合窗口函数)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 聚合函数 vs 窗口函数](#31-聚合函数-vs-窗口函数)
  - [3.2 FRAME 窗口帧](#32-frame-窗口帧)
  - [3.3 OVER 子句三要素](#33-over-子句三要素)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **使用字符串函数**：`concat`/`upper`/`lower`/`substr`/`length`/`replace`/`split_part`。
2. **使用日期函数**：`now`/`current_date`/`date_trunc`/`age`/`extract`/`to_char`。
3. **使用数值与转换**：`round`/`ceil`/`floor`/`::` 类型转换。
4. **窗口函数**：理解 `OVER PARTITION BY ORDER BY`。
5. **排名与偏移**：ROW_NUMBER/RANK/DENSE_RANK、LAG/LEAD/NTILE。
6. **聚合窗口**：配合窗口实现累计求和、移动平均。

---

## 二、理论知识

### 2.1 内置函数概览

PostgreSQL 提供 300+ 内置函数，按用途分为：字符串、日期时间、数值、类型转换、逻辑、网络、JSON 等。本节约 90% 常用函数。

### 2.2 字符串函数

```sql
SELECT
  concat('a', '-', 'b')            AS 连接,
  upper('hello') AS 大写, lower('HeLLo') AS 小写,
  length('hello')                  AS 长度,
  substring('hello' from 2 for 3)  AS 子串,
  replace('a-b-c', '-', '::')      AS 替换,
  split_part('a,b,c', ',', 2)      AS 分割取第2段,
  trim('  hi  ')                   AS 去空格;
```

### 2.3 日期时间函数

```sql
SELECT
  now()                AS 当前时刻,
  CURRENT_DATE         AS 今天,
  date_trunc('month', now())  AS 本月1号,
  age('2020-01-01')    AS 距今间隔,
  EXTRACT(YEAR FROM now())  AS 年,
  EXTRACT(DAY FROM now())   AS 日,
  to_char(now(), 'YYYY-MM-DD HH24:MI') AS 格式化;
```

### 2.4 数值与类型函数

```sql
SELECT
  round(3.14159, 2) AS 四舍五入,
  ceil(3.2)  AS 向上取整,
  floor(3.8) AS 向下取整,
  power(2, 10) AS 幂,
  random()   AS 随机,
  '42'::int  AS 字符串转整数,
  12.5::int  AS 数值转整数;   -- 截断
```

### 2.5 窗口函数入门

窗口函数**计算时保留每一行**（不合并行），在一组「窗口」内做计算。语法：

```sql
函数() OVER (PARTITION BY 分组 ORDER BY 排序 窗口帧)  AS 别名
```

```sql
-- 每人分数在城市内的名次（不合并行）
SELECT name, city, score,
       RANK() OVER (PARTITION BY city ORDER BY score DESC) AS city_rank
FROM users;
```

### 2.6 排名窗口 ROW_NUMBER/RANK/DENSE_RANK

| 函数 | 特点 |
| --- | --- |
| ROW_NUMBER() | 连续递增行号，不并列 |
| RANK() | 并列共享名次，但会跳号（1,1,3） |
| DENSE_RANK() | 并列共享名次，不跳号（1,1,2） |

```sql
SELECT name, score,
       ROW_NUMBER() OVER (ORDER BY score DESC) rn,
       RANK()       OVER (ORDER BY score DESC) rk,
       DENSE_RANK() OVER (ORDER BY score DESC) drk
FROM users;
```

### 2.7 偏移窗口 LAG/LEAD/NTILE

```sql
LAG(col, n)  OVER (ORDER BY date)  -- 取前 n 行值
LEAD(col, n) OVER (ORDER BY date)  -- 取后 n 行值
NTILE(n)     OVER (ORDER BY date)  -- 分桶（分段）
PERCENT_RANK / CUME_DIST             -- 分布
```

LAG/LEAD 常用于环比、同比计算（与上一期比较）。

### 2.8 聚合窗口函数

聚合函数也能配 `OVER` 用，实现累计求和非合并行：

```sql
SELECT date, amount,
       SUM(amount) OVER (ORDER BY date) AS 累计金额  -- 累加到当前行
FROM sales;
```

---

## 三、核心概念解析

### 3.1 聚合函数 vs 窗口函数

| 维度 | 聚合函数 | 窗口函数 |
| --- | --- | --- |
| 行数 | 多行合成一行 | 行数不变，附加计算列 |
| 语法 | 无 OVER | 必须有 OVER |
| 场景 | 分组报表 | 排行、累计、比例 |

### 3.2 FRAME 窗口帧

OVER 可指定计算范围（帧）：

```sql
-- 默认帧：从分区起点到当前行（常用于累计）
SUM(amount) OVER (ORDER BY date)

-- 显式帧：最近 3 天移动平均
AVG(amount) OVER (ORDER BY date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)

-- 全分区
SUM(amount) OVER (PARTITION BY month ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
```

有 `ORDER BY` 时默认帧为「起点到当前行」（累计）；无 ORDER BY 时为全分区。

### 3.3 OVER 子句三要素

- `PARTITION BY`：分区（相当于分组），可选。
- `ORDER BY`：分区内排序，决定帧范围，可选。
- `ROWS/RANGE 帧`：精确范围，可选，默认由 ORDER BY 推断。

---

## 四、关键知识点总结

- **字符串**：concat/upper/substr/replace/split_part。
- **日期**：now/current_date/date_trunc/age/extract/to_char。
- **数值**：round/ceil/floor/power/random、`::` 强转。
- **窗口函数**：`OVER(PARTITION BY ... ORDER BY ...)` 行不合并。
- **排名**：ROW_NUMBER/RANK/DENSE_RANK 并列差异。
- **偏移**：LAG/LEAD（前后行）、NTILE（分桶）。
- **聚合窗口**：SUM/AVG + OVER 实现累计与移动平均。

---

## 五、实战练习

### 练习一：01-builtin-func.sql —— 常用内置函数

**任务描述**：字符串/日期/数值函数综合演示。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day09 - 函数与窗口函数/Code/01-builtin-func.sql"
```

### 练习二：02-window-func.sql —— 窗口函数

**任务描述**：排名、LAG/LEAD、累计求和、移动平均、NTILE。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day09 - 函数与窗口函数/Code/02-window-func.sql"
```

### 练习三：报表实战

基于 `sales(date, product, amount)` 表，计算每个商品的月累计销售额、年度排名，以及与上月的环比增长率。

---

## 下节预告

下一节 **Day10** 将进入 **索引与执行计划**：掌握 B-tree/GIN/GiST/BRIN、普通/唯一/表达式/部分/覆盖索引，学会用 `EXPLAIN ANALYZE` 解读与优化查询。