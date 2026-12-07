# Day06 - HTTPS 与证书

> 本章节掌握 Nginx 的 TLS/SSL 能力。理解证书原理，学会用 OpenSSL 自签证书、配置 `ssl_certificate`、HTTP→HTTPS 强制跳转、启用 HTTP/2，并优化 TLS 协议与加密套件。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 HTTPS 与证书原理](#21-https-与证书原理)
  - [2.2 证书类型与申请途径](#22-证书类型与申请途径)
  - [2.3 自签证书 OpenSSL](#23-自签证书-openssl)
  - [2.4 ssl_certificate 配置](#24-ssl_certificate-配置)
  - [2.5 强制 HTTPS 跳转](#25-强制-https-跳转)
  - [2.6 HTTP/2 与协议优化](#26-http2-与协议优化)
  - [2.7 TLS 会话缓存与安全头](#27-tls-会话缓存与安全头)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 对称 vs 非对称加密](#31-对称-vs-非对称加密)
  - [3.2 SSL 证书 vs 私钥 vs 链](#32-ssl-证书-vs-私钥-vs-链)
  - [3.3 免费证书 Let's Encrypt](#33-免费证书-lets-encrypt)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **理解 HTTPS 握手与证书**。
2. **用 OpenSSL 生成自签证书**。
3. **配置 ssl server**，启用 HTTP/2。
4. **配置 HTTP→HTTPS 强制跳转**。
5. **优化 TLS 协议与加密套件**。

---

## 二、理论知识

### 2.1 HTTPS 与证书原理

HTTPS = HTTP + TLS 加密。核心流程（TLS 握手）简化：

1. 客户端请求，服务器返回**证书**（含公钥与签名）。
2. 客户端用 CA 公钥验证证书可信、域名匹配。
3. 双方协商密钥，之后用**对称加密**传输数据。

作用三件套：**加密传输**（防窃听）、**身份验证**（防冒充）、**完整性**（防篡改）。

### 2.2 证书类型与申请途径

- **DV 域名型**：验证域名所有权，如 Let's Encrypt 免费证书，个人/普通适用。
- **OV 组织型 / EV 扩展型**：验证组织，付费，企业/金融适用。
- 权威 CA：Let's Encrypt、DigiCert、GlobalSign、国内云厂商证书。

### 2.3 自签证书 OpenSSL

本地/内网测试用（浏览器会警告不受信，仅为演示）:

```bash
mkdir -p /etc/nginx/ssl && cd /etc/nginx/ssl
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout server.key -out server.crt \
  -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
```

生成 `server.key`（私钥）与 `server.crt`（自签证书）。

### 2.4 ssl_certificate 配置

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    ssl_certificate     /etc/nginx/ssl/example.crt;
    ssl_certificate_key /etc/nginx/ssl/example.key;

    root /var/www/site;
    index index.html;
}
```

`listen 443 ssl;` 启用该端口的 TLS。

### 2.5 强制 HTTPS 跳转

用一个 80 端口 server 把 HTTP 跳转到 HTTPS：

```nginx
server {
    listen 80;
    server_name example.com;
    return 301 https://$host$request_uri;   # 301 永久跳转
}
```

也可用 302（临时）或兼容性判断 `if ($scheme = http) { return 301 ... }`。

### 2.6 HTTP/2 与协议优化

```nginx
server {
    listen 443 ssl http2;      # 开启 HTTP/2(多路复用)
    ssl_protocols TLSv1.2 TLSv1.3;          # 只允许安全协议
    ssl_ciphers HIGH:!aNULL:!MD5;           # 安全套件
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;      # 会话缓存减少握手
    ssl_session_timeout 10m;
}
```

- `http2`：多路复用，降低延迟。
- `ssl_protocols`：禁用过旧的 SSLv3/TLSv1.0/1.1（有漏洞）。
- 生产建议 `TLSv1.2 TLSv1.3`。

### 2.7 TLS 会话缓存与安全头

常用安全增强：

```nginx
ssl_session_cache   shared:SSL:10m;
ssl_session_timeout 10m;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Content-Type-Options    nosniff;
add_header X-Frame-Options           SAMEORIGIN;
```

`HSTS` 告知浏览器一段时间内强制 HTTPS，防降级攻击。

---

## 三、核心概念解析

### 3.1 对称 vs 非对称加密

- **非对称**（RSA/ECC）：公钥加密、私钥解密，用于握手交换密钥与签名验证，慢。
- **对称**（AES/ChaCha）：数据传输加密，快。
- 实际：握手用非对称协商出**共享对称密钥**，之后用对称加密传数据。

### 3.2 SSL 证书 vs 私钥 vs 链

- **证书（.crt/.pem）**：公开，含公钥与 CA 签名。
- **私钥（.key）**：机密，必须保密。
- **证书链（chain）**：中间 CA 证书，补全信任链，某些证书需配置。

```nginx
ssl_certificate     /path/fullchain.pem;   # 站点证书 + 中间链
ssl_certificate_key /path/private.key;     # 私钥
```

### 3.3 免费证书 Let's Encrypt

- 用 **certbot** 申请：`certbot --nginx -d example.com`。
- 自动续期：`certbot renew` + cron。
- 申请时要求域名可解析且 80/443 可访问（需 CA 验证）。
- 生产建议直接使用，避免自签浏览器警告。

---

## 四、关键知识点总结

- **HTTPS**：TLS 加密传输，防窃听/冒充/篡改。
- **证书**：公钥 + CA 签名，验证身份与域名。
- **自签**：`openssl req -x509` 生成测试证书。
- **配置**：`listen 443 ssl`、`ssl_certificate`、`ssl_certificate_key`。
- **强制跳转**：80 server `return 301 https://$host$request_uri`。
- **HTTP/2**：`http2`、安全协议 `TLSv1.2 TLSv1.3`、会话缓存。

---

## 五、实战练习

### 练习一：gen_selfsigned.sh —— 生成自签证书

**任务描述**：OpenSSL 生成自签证书与私钥。

**运行方式**

```bash
bash "Day06 - HTTPS与证书/Code/gen_selfsigned.sh"
```

### 练习二：https_server.conf —— 完整 HTTPS 站点

**任务描述**：监听 443、HTTP/2、TLS 优化、安全头。

**运行方式**：复制到 conf.d，`nginx -t && reload`，用 `curl -I https://localhost -k` 验证。

### 练习三：强制跳转 + HSTS

给 80 端口配 301 跳转，并加 HSTS 头，验证 `curl -I http://...` 看到 301。

---

## 下节预告

下一节 **Day07** 将进入 **动静分离与缓存**：掌握静态资源缓存、proxy_cache 反向代理缓存与 gzip 压缩，显著提升响应速度。