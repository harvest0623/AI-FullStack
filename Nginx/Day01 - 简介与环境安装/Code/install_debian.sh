#!/usr/bin/env bash
# ============================================================
# 文件名称: install_debian.sh
# 文件用途: Day01 在 Debian/Ubuntu 上安装 Nginx 并验证
# 执行方式: bash "Day01 - 简介与环境安装/Code/install_debian.sh"
# ============================================================
set -e

echo "==> 1. 更新软件源"
sudo apt update

echo "==> 2. 安装 Nginx"
sudo apt install -y nginx

echo "==> 3. 查看版本"
nginx -v

echo "==> 4. 启动并设置开机自启"
sudo systemctl start nginx
sudo systemctl enable nginx

echo "==> 5. 查看服务状态"
sudo systemctl status nginx --no-pager -l

echo "==> 6. 配置校验"
sudo nginx -t

echo "==> 7. 访问默认页(本机)"
curl -s -I http://localhost/

echo "==> OK. 默认欢迎页位于 /usr/share/nginx/html/index.html"