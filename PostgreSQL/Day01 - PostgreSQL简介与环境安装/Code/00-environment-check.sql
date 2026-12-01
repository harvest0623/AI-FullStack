-- ============================================================
-- 文件名称: 00-environment-check.sql
-- 文件用途: PostgreSQL 环境检查脚本
--           查看版本、连接信息、库/Schema/角色、关键设置
--           用于确认 PostgreSQL 14+ 环境是否就绪
-- 执行方式: psql -U postgres -d postgres -f 00-environment-check.sql
--           或在 psql 交互内: \i 00-environment-check.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. 查看 PostgreSQL 服务器版本
-- ------------------------------------------------------------
SELECT version();

-- ------------------------------------------------------------
-- 2. 查看当前连接用户与数据库
-- ------------------------------------------------------------
SELECT current_user AS current_user,
       current_database() AS current_database,
       session_user AS session_user;

-- ------------------------------------------------------------
-- 3. 查看服务器端口与主机
-- ------------------------------------------------------------
SHOW port;
SHOW server_version;

-- ------------------------------------------------------------
-- 4. 查看当前数据库下的所有 Schema
--    public 是默认 schema，information_schema/pg_catalog 为系统
-- ------------------------------------------------------------
SELECT schema_name, schema_owner
FROM information_schema.schemata;

-- ------------------------------------------------------------
-- 5. 查看所有数据库（\l 的 SQL 版）
-- ------------------------------------------------------------
SELECT datname AS database_name,
       pg_get_userbyid(datdba) AS owner,
       pg_encoding_to_char(encoding) AS encoding
FROM pg_database
ORDER BY datname;

-- ------------------------------------------------------------
-- 6. 查看所有角色/用户（\du 的 SQL 版）
-- ------------------------------------------------------------
SELECT rolname AS role_name,
       rolsuper AS is_superuser,
       rolcreatedb AS can_create_db,
       rolcanlogin AS can_login
FROM pg_roles
ORDER BY rolname;

-- ------------------------------------------------------------
-- 7. 查看当前数据库的所有表（\dt 的 SQL 版，只列 public 下）
-- ------------------------------------------------------------
SELECT tablename, schemaname
FROM pg_tables
WHERE schemaname = 'public';

-- ------------------------------------------------------------
-- 8. 查看共享内存配置（性能相关，生产常调整）
-- ------------------------------------------------------------
SHOW shared_buffers;
SHOW max_connections;

-- ------------------------------------------------------------
-- 9. 查看 WAL 与日志相关设置
-- ------------------------------------------------------------
SHOW wal_level;
SHOW logging_collector;

-- ------------------------------------------------------------
-- 10. 连接信息汇总
-- ------------------------------------------------------------
SELECT inet_server_addr() AS server_addr,
       inet_server_port() AS server_port,
       inet_client_addr() AS client_addr,
       inet_client_port() AS client_port;

-- ============================================================
-- 环境检查完毕。
-- 若 version >= 14、default schema=public、用户 postgres 存在，
-- 则本地环境合格，可继续后续 Day。
-- ============================================================