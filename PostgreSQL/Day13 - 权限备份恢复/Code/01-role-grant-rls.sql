-- ============================================================
-- 文件名称: 01-role-grant-rls.sql
-- 文件用途: Day13 角色、权限与行级安全
--           演示角色/组角色、GRANT/REVOKE、RLS 行级安全
-- 执行方式: psql -U postgres -d mydb -f 01-role-grant-rls.sql
--        ⚠️ 需以超级用户/postgres 身份执行
-- ============================================================

-- ------------------------------------------------------------
-- 1. 创建演示表与数据
-- ------------------------------------------------------------
DROP TABLE IF EXISTS tenants;
DROP TABLE IF EXISTS orders;

CREATE TABLE tenants (
  id     SERIAL PRIMARY KEY,
  name   VARCHAR(50),
  amount NUMERIC(10,2)
);
INSERT INTO tenants (name, amount) VALUES
  ('租户A', 100), ('租户B', 200), ('租户C', 300);

CREATE TABLE orders (
  id      SERIAL PRIMARY KEY,
  order_no VARCHAR(20),
  amount  NUMERIC(10,2)
);

-- ------------------------------------------------------------
-- 2. 创建角色
-- ------------------------------------------------------------
-- 移除旧角色避免重复报错
DROP ROLE IF EXISTS app_user;
DROP ROLE IF EXISTS readers;

-- 登录角色
CREATE ROLE app_user LOGIN PASSWORD 'app_secret';
-- 组角色（不可直接登录）
CREATE ROLE readers;

-- 数据库连接与模式使用权限
GRANT CONNECT ON DATABASE mydb TO app_user;
GRANT USAGE  ON SCHEMA public TO app_user;

-- ------------------------------------------------------------
-- 3. 表级权限
-- ------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE ON tenants TO app_user;
GRANT SELECT ON tenants TO readers;
GRANT SELECT ON orders TO app_user;
GRANT SELECT ON orders TO readers;

-- 组角色 readers 再授予 app_user（成员继承）
GRANT readers TO app_user;

-- identity 序列需要 USAGE（本例 tenants 用 SERIAL，仍需要序列权限）
GRANT USAGE, SELECT ON SEQUENCE tenants_id_seq TO app_user;

-- ------------------------------------------------------------
-- 4. 默认权限：未来新建表自动给 readers SELECT
-- ------------------------------------------------------------
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO readers;

-- ------------------------------------------------------------
-- 5. REVOKE 回收部分权限
-- ------------------------------------------------------------
REVOKE DELETE ON tenants FROM app_user;   -- 禁止删除

-- ------------------------------------------------------------
-- 6. 查看权限
-- ------------------------------------------------------------
SELECT grantee, privilege_type
FROM information_schema.table_privileges
WHERE table_name IN ('tenants','orders')
ORDER BY grantee, privilege_type;

-- ------------------------------------------------------------
-- 7. 行级安全（RLS）
-- ------------------------------------------------------------
-- 新建带租户标识的表
CREATE TABLE IF NOT EXISTS tenant_data (
  id        SERIAL PRIMARY KEY,
  tenant_name TEXT,
  value      INT
);
TRUNCATE tenant_data;
INSERT INTO tenant_data (tenant_name, value)
SELECT 'alice', g + 1 FROM generate_series(1, 3) g;
INSERT INTO tenant_data (tenant_name, value)
SELECT 'bob', g + 10 FROM generate_series(1, 2) g;

-- 开启 RLS
ALTER TABLE tenant_data ENABLE ROW LEVEL SECURITY;

-- 无策略时所有非属主角色看不到任何行
SELECT * FROM tenant_data;   -- 属主(postgres)可见全部

-- 创建策略：按当前用户名匹配 tenant_name
DROP POLICY IF EXISTS tenant_data_policy ON tenant_data;
CREATE POLICY tenant_data_policy ON tenant_data
USING (tenant_name = current_user);

-- 验证：分别以 alice / bob 登录可见各自行（见说明）
-- 提示：SET ROLE 需 superuser
SET ROLE app_user;
  -- app_user 非属主，受 RLS 限制
  SELECT current_user, * FROM tenant_data;
RESET ROLE;

-- ------------------------------------------------------------
-- 8. 清理（注释，避免重复执行中断）
-- ------------------------------------------------------------
-- DROP POLICY IF EXISTS tenant_data_policy ON tenant_data;
-- ALTER TABLE tenant_data DISABLE ROW LEVEL SECURITY;