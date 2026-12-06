-- ============================================================
-- 文件名称: 02-fulltext.sql
-- 文件用途: Day14 全文检索
--           演示 tsvector/tsquery、to_tsvector、ts_rank、GIN 索引
-- 执行方式: psql -U postgres -d mydb -f 02-fulltext.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 建文章表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS articles;

CREATE TABLE articles (
  id    SERIAL PRIMARY KEY,
  title TEXT,
  body  TEXT
);

INSERT INTO articles (title, body) VALUES
  ('PostgreSQL 介绍',      'PostgreSQL is a powerful open source relational database.'),
  ('学习窗口函数',         'Learning window functions helps rank and aggregate data well.'),
  ('RAG 与向量检索',       'Retrieval Augmented Generation uses vector search for AI.'),
  ('数据库索引优化',       'Creating proper indexes speeds up database queries dramatically.');

-- ------------------------------------------------------------
-- 2. 生成 tsvector 文档（DEFAULT 分词使用数据库默认语言配置）
-- ------------------------------------------------------------
SELECT id, title,
       to_tsvector('english', title || ' ' || body) AS doc
FROM articles;

-- ------------------------------------------------------------
-- 3. 全文检索查询：@@ tsquery
-- ------------------------------------------------------------
-- 简单查询一个词
SELECT id, title
FROM articles
WHERE to_tsvector('english', body) @@ to_tsquery('english', 'database');

-- 组合：AND / OR / 前缀
SELECT id, title
FROM articles
WHERE to_tsvector('english', body) @@ to_tsquery('english', 'database & index');

SELECT id, title
FROM articles
WHERE to_tsvector('english', body) @@ to_tsquery('english', 'vector | database');

-- plainto_tsquery：把整句按空格分词 AND
SELECT id, title
FROM articles
WHERE to_tsvector('english', body) @@ plainto_tsquery('english', 'vector search');

-- ------------------------------------------------------------
-- 4. 相关度排名 ts_rank
-- ------------------------------------------------------------
SELECT id, title, ts_rank(to_tsvector('english', body),
                          to_tsquery('english', 'database')) AS rank
FROM articles
ORDER BY rank DESC;

-- ------------------------------------------------------------
-- 5. 持续化 + 表达式 GIN 索引
--    生成列把向量物化，避免每次查询重算
-- ------------------------------------------------------------
ALTER TABLE articles
ADD COLUMN body_tsv tsvector
GENERATED ALWAYS AS (to_tsvector('english', body)) STORED;

CREATE INDEX idx_articles_body_tsv ON articles USING GIN (body_tsv);

-- 用索引列查询
SELECT id, title
FROM articles
WHERE body_tsv @@ to_tsquery('english', 'postgresql');

-- 查看执行计划（数据量小可能还是 Seq，说明即可）
EXPLAIN (ANALYZE, COSTS OFF)
SELECT id, title FROM articles WHERE body_tsv @@ to_tsquery('english', 'index');

-- ------------------------------------------------------------
-- 6. 高亮摘要 ts_headline
-- ------------------------------------------------------------
SELECT id, ts_headline('english', body,
                       to_tsquery('english', 'vector'))
  AS headline
FROM articles
WHERE body_tsv @@ to_tsquery('english', 'vector');

-- ------------------------------------------------------------
-- 说明：中文全文检索需中文分词器扩展（zhparser 等），此处用英文演示分词原理
-- ------------------------------------------------------------