# Day13 - 权限、备份与恢复

> 本章节掌握 PostgreSQL 的安全与运维。理解角色/用户、`GRANT/REVOKE` 权限管理、行级安全（RLS），掌握 `pg_dump`/`pg_dumpall` 备份与 `psql`/`pg_restore` 恢复，并用 Python（psycopg2）连接 PostgreSQL。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识）
  - [2.1 角色与用户（ROLE / USER）](#21-角色与用户role--user)
  - [2.2 GRANT / REVOKE 权限管理](#22-grant--revoke-权限管理)
  - [2.3 权限层级与默认权限](#23-权限层级与默认权限)
  - [2.4 行级安全（RLS）](#24-行级安全rls)
  - [2.5 数据库备份 pg_dump / pg_dumpall](#25-数据库备份-pg_dump--pg_dumpall)
  - [2.6 数据库恢复 psql / pg_restore](#26-数据库恢复-psql--pg_restore)
  - [2.7 Python 连接 psycopg2](#27-python-连接-psycopg2)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 角色登录 vs 组角色](#31-角色登录-vs-组角色)
  - [3.2 RLS 工作方式](#32-rls-工作方式)
  - [3.3 最小权限原则](#33-最小权限原则)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **创建与管理角色**：登录角色、组角色、`CREATE ROLE`。
2. **授权与回收**：`GRANT`/`REVOKE` 表级/库级权限。
3. **行级安全（RLS）**：按当前用户限制可见行。
4. **备份恢复**：`pg_dump` 逻辑备份、`psql`/`pg_restore` 恢复。
5. **Python 连接**：psycopg2 增删改查与事务。

---

## 二、理论知识

### 2.1 角色与用户（ROLE / USER）

PostgreSQL 中「角色（ROLE）」统一了用户与组的语义：

```sql
CREATE ROLE app_user LOGIN PASSWORD 'secret';            -- 可登录用户
CREATE USER app_user2 PASSWORD 'secret';                 -- 等价 CREATE ROLE ... LOGIN
CREATE ROLE readers;                                     -- 组角色
CREATE ROLE alumni INHERIT  LOGIN;                       -- 继承权限的登录角色
DROP ROLE readers;
ALTER ROLE app_user CREATEDB;                            -- 允许建库
```

`LOGIN` 属性决定能否连接；无 `LOGIN` 的角色作为组使用。

### 2.2 GRANT / REVOKE 权限管理

```sql
-- 连接/建对象权限
GRANT CONNECT ON DATABASE mydb TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;

-- 表级权限
GRANT SELECT, INSERT, UPDATE, DELETE ON products TO app_user;
GRANT ALL ON products TO app_user;

-- 序列权限（identity/serial 需要）
GRANT USAGE, SELECT ON SEQUENCE products_id_seq TO app_user;

-- 回收
REVOKE DELETE ON products FROM app_user;
```

### 2.3 权限层级与默认权限

- 表/视图/序列：`SELECT`、`INSERT`、`UPDATE`、`DELETE`、`TRUNCATE`、`REFERENCES`、`TRIGGER`。
- 函数：`EXECUTE`。
- Schema：`USAGE`、`CREATE`。
- 数据库：`CONNECT`、`TEMPORARY`、`CREATE`。
- 可用 `ALTER DEFAULT PRIVILEGES` 设置未来对象的默认权限，配合 `GRANT` 给组角色。

### 2.4 行级安全（RLS）

RLS 允许按**当前用户**做行级过滤：

```sql
-- 开启 RLS
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;

-- 策略：只能看到自己租户(tenant_id)的行
CREATE POLICY tenant_policy ON tenants
USING (tenant_id = current_user);
```

- `USING` 过滤 SELECT/UPDATE/DELETE 看到的行。
- 表属主默认不受 RLS 限制（除非 `FORCE ROW LEVEL SECURITY`）。

### 2.5 数据库备份 pg_dump / pg_dumpall

```bash
# 单库逻辑备份为 SQL
pg_dump -U postgres -d mydb -f mydb.sql
# 只备份数据不含结构
pg_dump -U postgres -d mydb --data-only -f mydb_data.sql
# 只备份结构
pg_dump -U postgres -d mydb --schema-only -f mydb_schema.sql
# 自定义格式（压缩，供 pg_restore）
pg_dump -U postgres -Fc -d mydb -f mydb.dump
# 备份全部集群（角色+库）
pg_dumpall -U postgres -f all.sql
```

### 2.6 数据库恢复 psql / pg_restore

```bash
# SQL 脚本格式用 psql 恢复
psql -U postgres -d mydb -f mydb.sql
# 创建新库后恢复
createdb -U postgres mydb_new
psql -U postgres -d mydb_new -f mydb.sql

# 自定义 dump 格式用 pg_restore
pg_restore -U postgres -d mydb -C -f  mydb.dump
```

`-C` 先建库，`-c` 先删后建，`-d` 指定目标库。

### 2.7 Python 连接 psycopg2

```python
import psycopg2

conn = psycopg2.connect(host="localhost", dbname="mydb",
                        user="app_user", password="secret")
cur = conn.cursor()
cur.execute("SELECT version();")
print(cur.fetchone())
conn.close()
```

用 `with conn: ` 管理事务，用参数化 `%s` 防注入。

---

## 三、核心概念解析

### 3.1 角色登录 vs 组角色

- **登录角色**：带 `LOGIN`，可连接建会话。
- **组角色**：无 `LOGIN`，用于收纳权限，`GRANT group TO member`。
- 继承通过 `INHERIT` 属性，默认继承成员权限。

### 3.2 RLS 工作方式

- 开启 `ROW LEVEL SECURITY` 后，默认无策略时**禁止所有行访问**（表空）。
- 需显式创建 `POLICY` 允许访问。
- 表属主默认绕过 RLS；`FORCE ROW LEVEL SECURITY` 可强制属主也受限。

### 3.3 最小权限原则

- 只授予业务必需权限，按角色分批。
- 用 `ALTER DEFAULT PRIVILEGES` 给新表统一授权。
- 生产环境避免以 `postgres` 超级用户运行应用。

---

## 四、关键知识点总结

- **角色**：`CREATE ROLE ... LOGIN`、`ALTER ROLE`、`DROP ROLE`。
- **GRANT / REVOKE**：库/模式/表/序列/函数权限。
- **默认权限**：`ALTER DEFAULT PRIVILEGES`。
- **RLS**：`ENABLE ROW LEVEL SECURITY` + `CREATE POLICY`，按当前用户过滤行。
- **备份**：`pg_dump`（-Fc 自定义、--schema-only、--data-only）、`pg_dumpall`。
- **恢复**：`psql -f`（SQL）、`pg_restore`（dump）。
- **Python**：psycopg2 连接、`%s` 参数化、`with conn` 事务。

---

## 五、实战练习

### 练习一：01-role-grant-rls.sql —— 角色、权限与 RLS

**任务描述**：建角色/组角色，授表权限、序列权限、开启 RLS。

**运行方式**

```bash
psql -U postgres -d mydb -f "Day13 - 权限备份恢复/Code/01-role-grant-rls.sql"
```

### 练习二：02-pg_dump-restore.sql/bash —— 备份与恢复

**任务描述**：演示 pg_dump/createdb/psql 恢复命令（需在 shell 中执行）。

**运行方式**

```bash
bash "Day13 - 权限备份恢复/Code/02-pg_dump-restore.sh"
```

### 练习三：03-connect.py —— Python 连接

**任务描述**：psycopg2 连接查询与写入。

**运行方式**

```bash
pip install psycopg2-binary
python "Day13 - 权限备份恢复/Code/03-connect.py"
```

### 练习四：安全实战

设计一个「用户只能查看自己租户数据」的 RLS 策略，并用不同角色验证隔离。

---

## 下节预告

下一节 **Day14** 将进入 **数据库设计、JSON 与性能优化**：掌握设计范式、JSONB 高效查询与 GIN 索引、全文检索（tsvector），并给出性能调优清单与 AI 应用落地思路。