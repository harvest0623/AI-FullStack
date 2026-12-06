#!/usr/bin/env bash
# ============================================================
# 文件名称: test_commands.sh
# 文件用途: Day01 常用 Nginx 管理命令演示
# 执行方式: bash "Day01 - 简介与环境安装/Code/test_commands.sh"
# ============================================================
set -e

echo "==> 1. 查看 Nginx 二进制与模块"
nginx -V 2>&1 || true

echo "==> 2. 配置校验(重点)"
sudo nginx -t

echo "==> 3. 查看配置层级结构"
echo "--- nginx.conf 关键行(过滤注释/空行) ---"
sudo grep -vE '^\s*(#|$)' /etc/nginx/nginx.conf | head -40

echo "==> 4. 查看已启用站点"
ls -l /etc/nginx/sites-enabled/

echo "==> 5. 重新加载配置(优雅,不断连接)"
sudo systemctl reload nginx
echo "reload 完成"

echo "==> 6. 用 curl 验证默认站点"
curl -s http://localhost/ | head -10

echo "==> 7. 查看日志文件列表"
ls -lh /var/log/nginx/