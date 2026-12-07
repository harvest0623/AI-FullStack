#!/usr/bin/env bash
# ============================================================
# 文件名称: gen_selfsigned.sh
# 文件用途: Day06 用 OpenSSL 生成自签证书(测试用)
# 执行方式: bash "Day06 - HTTPS与证书/Code/gen_selfsigned.sh"
# ============================================================
set -e

DIR=/etc/nginx/ssl
mkdir -p "$DIR"

CN=${1:-localhost}   # 可传域名，如: bash gen_selfsigned.sh api.example.com

echo "==> 生成私钥与自签证书 (CN=$CN)"
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout "$DIR/server.key" \
  -out   "$DIR/server.crt" \
  -subj "/CN=$CN" \
  -addext "subjectAltName=DNS:$CN,IP:127.0.0.1"

echo "==> 设置权限(私钥安全)"
chown root:root "$DIR/server.key" "$DIR/server.crt"
chmod 600 "$DIR/server.key"
chmod 644 "$DIR/server.crt"

echo "==> 生成完成"
ls -lh "$DIR"
echo
echo "证书(SAN):"
openssl x509 -in "$DIR/server.crt" -noout -subject -ext subjectAltName