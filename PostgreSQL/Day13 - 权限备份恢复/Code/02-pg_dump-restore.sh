#!/usr/bin/env bash
# ============================================================
# 文件名称: 02-pg_dump-restore.sh
# 文件用途: Day13 数据库备份与恢复演示
#           演示 pg_dump / pg_dumpall / createdb / psql / pg_restore
# 执行方式: bash "Day13 - 权限备份恢复/Code/02-pg_dump-restore.sh"
#        ⚠️ 需已安装 PostgreSQL 客户端，并正确配置 postgres 密码
# ============================================================

set -e  # 出错即停

DB=mydb
HOST=localhost
USER=postgres
DIR="$(cd "$(dirname "$0")" && pwd)"
OUT="$DIR/backup"
mkdir -p "$OUT"

# 导出环境变量供 psql 使用(避免交互输密码)
# 若已配置 ~/.pgpass 或 trust 认证可省略 PGPASSWORD
export PGPASSWORD=postgres   # 请改成你的实际密码或删除此行

echo "==> 1. 全量备份为 SQL 脚本"
pg_dump -h "$HOST" -U "$USER" -d "$DB" -f "$OUT/mydb.sql"
ls -lh "$OUT/mydb.sql"

echo "==> 2. 仅结构（schema-only）"
pg_dump -h "$HOST" -U "$USER" -d "$DB" --schema-only -f "$OUT/mydb_schema.sql"

echo "==> 3. 仅数据（data-only）"
pg_dump -h "$HOST" -U "$USER" -d "$DB" --data-only -f "$OUT/mydb_data.sql"

echo "==> 4. 自定义压缩格式 dump（供 pg_restore）"
pg_dump -h "$HOST" -U "$USER" -Fc -d "$DB" -f "$OUT/mydb.dump"

echo "==> 5. 备份整个集群（所有角色+库）"
pg_dumpall -h "$HOST" -U "$USER" -f "$OUT/all.sql"

echo "==> 6. 创建新库并恢复 SQL 备份"
createdb -h "$HOST" -U "$USER" mydb_restore
psql -h "$HOST" -U "$USER" -d mydb_restore -f "$OUT/mydb.sql"

echo "==> 7. 删除测试库（可选，确认恢复成功后再执行）"
# dropdb -h "$HOST" -U "$USER" mydb_restore

echo "==> 完成。备份文件位于: $OUT"