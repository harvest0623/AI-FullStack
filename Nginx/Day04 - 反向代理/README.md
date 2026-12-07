# Day04 - 反向代理

> 本章节掌握 Nginx 反向代理机制。理解 `proxy_pass` 转发、`proxy_set_header` 透传真实客户端信息，并重点处理 WebSocket 与 SSE 流式代理——这是对接 Node/Nest/FastAPI 及 AI 大模型流式接口（SSE）的关键能力。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 什么是反向代理](#21-什么是反向代理)
  - [2.2 proxy_pass 基础](#22-proxy_pass-基础)
  - [2.3 proxy_set_header 透传头](#23-proxy_set_header-透传头)
  - [2.4 proxy_pass 带路径 vs 不带路径](#24-proxy_pass-带路径-vs-不带路径)
  - [2.5 反向代理常用指令](#25-反向代理常用指令)
  - [2.6 WebSocket 代理](#26-websocket-代理)
  - [2.7 SSE 流式转发（AI 场景）](#27-sse-流式转发ai-场景)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 透传真实 IP 的关键头](#31-透传真实-ip-的关键头)
  - [3.2 X-Forwarded-* 约定](#32-x-forwarded--约定)
  - [3.3 长连接 proxy_http_version](#33-长连接-proxy_http_version)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **配置 proxy_pass** 把请求转发给后端。
2. **透传真实客户端信息**：IP、协议、Host。
3. **对比带路径/不带路径的 proxy_pass**。
4. **配置 WebSocket 长连接代理**。
5. **配置 SSE 流式转发**，服务 AI 对话接口。

---

## 二、理论知识

### 2.1 什么是反向代理

反向代理位于**客户端与后端之间**，对外伪装成后端，实际把请求转发给内网的一个或多个后端服务：

```
客户端 → Nginx(反代) → 后端应用(Node/Nest/Python)
```

好处：隐藏后端、统一入口、负载分摊、缓存、安全防护、补全 HTTP 头。

### 2.2 proxy_pass 基础

```nginx
server {
    listen 80;
    server_name app.com;

    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

请求 `/api/xxx` 转发给 `127.0.0.1:3000`。

### 2.3 proxy_set_header 透传头

```nginx
location /api/ {
    proxy_pass http://backend;
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP        $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-Host $host;
}
```

后端通过这些头得到**真实客户端 IP、协议、域名**，而非 Nginx 的 IP。

### 2.4 proxy_pass 带路径 vs 不带路径

- **不带 URI**：原路径转发。`proxy_pass http://backend;` → `/api/foo` 原样。
- **带 URI**：替换匹配前缀。`location /api/ { proxy_pass http://backend/new/; }` → `/api/foo` 变为 `/new/foo`。

```nginx
location /api/ {
    proxy_pass http://127.0.0.1:3000;        # 保留 /api/
}
# 请求 /api/users → http://127.0.0.1:3000/api/users

location /api/ {
    proxy_pass http://127.0.0.1:3000/v2/;    # 替换前缀
}
# 请求 /api/users → http://127.0.0.1:3000/v2/users
```

### 2.5 反向代理常用指令

```nginx
proxy_connect_timeout 5s;      # 连接后端超时
proxy_read_timeout    60s;     # 读取响应超时(SSE 需调大)
proxy_send_timeout    60s;     # 发送请求超时
proxy_buffering off;           # 关闭缓冲(SSE 流式实时)
proxy_http_version 1.1;        # 开启后端长连接
proxy_set_header Connection "";
```

### 2.6 WebSocket 代理

WebSocket 需要升级协议头与长连接：

```nginx
location /ws/ {
    proxy_pass http://ws_backend;
    proxy_http_version 1.1;
    proxy_set_header Upgrade    $http_upgrade;    # 透传升级头
    proxy_set_header Connection "upgrade";        # 升级为 WebSocket
    proxy_read_timeout 3600s;                     # 长连接不断
    proxy_send_timeout 3600s;
}
```

`$http_upgrade` 若为空则 `Connection` 用空避免误升级。

### 2.7 SSE 流式转发（AI 场景）

AI 对话接口常基于 **SSE（Server-Sent Events）**，需关闭缓冲 + 调大超时：

```nginx
location /api/chat/stream {
    proxy_pass http://llm_backend;

    # SSE 关键：关闭缓冲，实时推送
    proxy_buffering off;
    proxy_cache off;
    chunked_transfer_encoding on;

    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP        $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Accel-Buffering no;   # 提示后端不要缓冲

    proxy_connect_timeout 30s;
    proxy_read_timeout    300s;              # 流式长时
    proxy_send_timeout    300s;
    proxy_busy_buffers_size 512k;
}
```

这样客户端能收到逐 token 的流式返回。

---

## 三、核心概念解析

### 3.1 透传真实 IP 的关键头

- `X-Real-IP`：直接放真实客户端 IP（`$remote_addr`）。
- `X-Forwarded-For`：追加委托人 IP（`$proxy_add_x_forwarded_for`），可链式累加。
- `X-Forwarded-Proto`：原始协议（http/https），后端据此判断是否安全连接。

### 3.2 X-Forwarded-* 约定

- 若后端前面只有 Nginx，直接透传即可。
- 若有多层代理，注意不要信任客户端伪造的 XFF，可配置 `set_real_ip_from` 配合 `real_ip_header` 取值。

### 3.3 长连接 proxy_http_version

- 默认 Nginx 用 HTTP/1.0 连后端，会导致后端 `Connection: close`，每次建连。
- 设 `proxy_http_version 1.1;` + `proxy_set_header Connection "";` 启用上游长连接，显著降开销（配合 upstream `keepalive`）。

---

## 四、关键知识点总结

- **反向代理**：客户端与后端之间转发，统一入口。
- **proxy_pass**：基础转发；带 URI 会替换匹配前缀。
- **proxy_set_header**：透传 Host/X-Real-IP/X-Forwarded-*/Proto。
- **WebSocket**：`Upgrade` + `Connection: upgrade` + 调大超时。
- **SSE**：`proxy_buffering off` + `proxy_cache off` + 长超时。
- **长连接**：`proxy_http_version 1.1` + 空 `Connection`。

---

## 五、实战练习

### 练习一：reverse_proxy.conf —— 基础反向代理

**任务描述**：把 `/api/` 转发到本地 Node/后端端口，透传真实头。

**运行方式**：复制到 conf.d，起一个后端（`node server.js`），curl 验证。

### 练习二：websocket_sse.conf —— WebSocket 与 SSE 流式

**任务描述**：配置 `/ws/` WebSocket 与 `/api/chat/stream` SSE 流式。

**运行方式**：加载后用支持 WS/SSE 的客户端连接验证长连接与流式。

### 练习三：前置练习 - 起一个 Node 流式后端

提供一个用 Node 起 SSE 的 `sse_server.js`，配合 Nginx 反向代理测试流式返回。

---

## 下节预告

下一节 **Day05** 将进入 **负载均衡 upstream**：掌握后端组、轮询/加权/最少连接/IP Hash/一致性 Hash，以及健康检查与故障转移。