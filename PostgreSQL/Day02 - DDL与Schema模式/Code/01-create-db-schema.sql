-- ============================================================
-- 文件名称: 01-create-db-schema.sql
-- 文件用途: 创建数据库与 Schema 的演示
-- 执行方式: psql -U postgres -d postgres -f 01-create-db-schema.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 创建测试数据库（若不存在）
--    PostgreSQL 不支持 CREATE DATABASE IF NOT EXISTS
--    用 \gexec 技巧或先检查再创建，此处以检查代替
-- ------------------------------------------------------------
SELECT datname FROM pg_database WHERE datname = 'mydb';

-- 说明：若上面无结果，请在 psql 交互中执行：
--   CREATE DATABASE mydb;
-- 或者用一个 DO 块按需创建（更智能，推荐下面方式）。

DO $$
BEGIN
   IF NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'mydb') THEN
      -- psql 直接执行 CREATE DATABASE 不能在事务/DO 块中
      -- RAISE NOTICE 用于提示，创建需用 \gexec 或在外部执行
      RAISE NOTICE '数据库 mydb 不存在，请在 psql 交互中执行 CREATE DATABASE mydb;';
   ELSE
      RAISE NOTICE '数据库 mydb 已存在';
   END IF;
END $$;

-- ------------------------------------------------------------
-- 2. 创建 Schema（需先 \c mydb 进入目标库）
-- ------------------------------------------------------------
-- 请在执行这些语句前先进入 mydb（在 psql 中执行 \c mydb）
\c mydb

CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS reports;

-- ------------------------------------------------------------
-- 3. 查看所有 Schema
-- ------------------------------------------------------------
SELECT schema_name, schema_owner
FROM information_schema.schemata
ORDER BY schema_name;

-- ------------------------------------------------------------
-- 4. 在指定 schema 下建一张示例表
--    演示完全限定名 database.schema.table
-- ------------------------------------------------------------
CREATE TABLE analytics.daily_stats (
  day DATE NOT NULL,
  active_users INT DEFAULT 0,
  PRIMARY KEY (day)
);

-- 查看该 schema 下的表
SELECT tablename, schemaname
FROM pg_tables
WHERE schemaname IN ('public','analytics','reports');

-- ============================================================
-- Schema 创建演示结束。
-- 提示：默认 schema 是 public；多 schema 用于逻辑分模块。
-- ============================================================