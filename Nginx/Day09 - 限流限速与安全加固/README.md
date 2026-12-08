# Day09 - 限流限速与安全加固

> 本章节掌握 Nginx 的访问控制与防护。理解 `limit_req` 漏桶限流、`limit_conn` 并发连接限制、`limit_rate` 限速、黑白名单访问控制与安全响应头，为高价值接口（如 AI 推理）建立防护。

---

## 目录

- [一、学习目标](#一学习目标）
- [二、理论知识](#二理论知识）
  - [2.1 限流的意义](#21-限流的意义）
  - [2.2 limit_req 漏桶限流](#22-limit_req-漏桶限流）
  - [2.3 limit_conn 并发连接限制](#23-limit_conn-并发连接限制）
  - [2.4 limit_rate 限速](#24-limit_rate-限速）
  - [2.5 访问控制 allow/deny](#25-访问控制-allowdeny）
  - [2.6 安全响应头](#26-安全响应头）
  - [2.7 与 AI 接口结合防护](#27-与-ai-接口结合防护）
- [三、核心概念解析](#三核心概念解析）
  - [3.1 漏桶 vs 令牌桶](#31-漏桶-vs-令牌桶）
  - [3.2 限流作用于 IP vs 接口](#32-限流作用于-ip-vs-接口）
  - [3.3 白名单绕过限流](#33-白名单绕过限流）
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **配置 limit_req 漏桶限流**。
2. **配置 limit_conn 并发限制**。
3. **配置 limit_rate 限速**。
4. **配置 allow/deny 黑白名单**。
5. **添加安全响应头**。
6. **为 AI 接口做防刷防护**。

---

## 二、理论知识

### 2.1 限流的意义

防止恶意刷接口、突发流量压垮后端或成本暴涨（尤其 AI 推理高成本）。Nginx 在入口层做限流，后端更安全。

### 2.2 limit_req 漏桶限流

按「每个 key 每秒请求速率」限制，超出排队或返回 503：

```nginx
http {
    # 定义限流区域: 按 IP 1r/s, 突发 burst=20
    limit_req_zone $binary_remote_addr zone=req_per_ip:10m rate=1r/s;

    server {
        location /api/ {
            limit_req zone=req_per_ip burst=20 nodelay;
            # burst 允许瞬间突发(排队), nodelay 突发立即处理
            limit_req_status 503;      # 超出返回状态码
            proxy_pass http://backend;
        }
    }
}
```

- `rate=1r/s`：每秒 1 次（可 `10r/s`、`1r/m`）。
- `burst`：桶容量，允许瞬时积压 N 个排队。
- `nodelay`：突发请求立即处理，否则会按速率延迟。

### 2.3 limit_conn 并发连接限制

限制同一 key 的**并发连接数**：

```nginx
http {
    limit_conn_zone $binary_remote_addr zone=conn_ip:10m;

    server {
        location /download/ {
            limit_conn conn_ip 10;          # 每 IP 最多 10 并发连接
            limit_conn_status 503;
        }
    }
}
```

`limit_conn` 常用于下载、防 CC 攻击（高频并发连接）。

### 2.4 limit_rate 限速

限制响应**传输速率**（每秒字节数）：

```nginx
location /download/ {
    limit_rate 200k;        # 每连接限速 200KB/s
    limit_rate_after 1m;    # 前 1MB 不限速(提速展示)
}
```

`limit_rate_after` 允许前段加速，适合大文件下载体验。

### 2.5 访问控制 allow/deny

按 IP 或内网 CIDR 放行/拒绝：

```nginx
location /admin/ {
    allow 192.168.1.0/24;   # 内网放行
    allow 10.0.0.7;         # 特定机器
    deny  all;              # 其余拒绝
}

# 或用 geo 按国家/网段映射(复杂场景)
```

也可全局 deny，再对白名单返回 403/404。

### 2.6 安全响应头

```nginx
add_header X-Content-Type-Options    nosniff;
add_header X-Frame-Options           SAMEORIGIN;
add_header Referrer-Policy           no-referrer;
add_header Content-Security-Policy   "default-src 'self'";
add_header Strict-Transport-Security "max-age=31536000" always;
add_header Permissions-Policy        "camera=(), microphone=(), geolocation=()";
server_tokens off;           # 隐藏 Nginx 版本号
```

`server_tokens off` 不暴露版本信息，降低被针对性攻击风险。

### 2.7 与 AI 接口结合防护

```nginx
# AI 对话接口防刷
location /api/generate/ {
    # 快速限流(默认 1 秒 1 个/ip)
    limit_req zone=ai_req burst=2 nodelay;

    # 断开超长连接
    proxy_read_timeout 300s;
    proxy_buffering off;             # SSE 流式
    proxy_pass http://llm_backend;
}

# 管理后台仅内网
location /admin/ {
    allow 192.168.0.0/16;
    deny all;
}
```

- 限流保护昂贵的 LLM 调用。
- 白名单保护管理面。
- 关闭 `server_tokens` 减少信息泄露。

---

## 三、核心概念解析

### 3.1 漏桶 vs 令牌桶

- **漏桶（limit_req）**：以恒定速率「出水」，即使突发也平滑处理，适合限速。
- **令牌桶（类比 burst）**：给「突发」桶额度，Nginx 的 `burst + nodelay` 近似令牌桶，允许突发。

### 3.2 限流作用于 IP vs 接口

```nginx
# 按 IP: limit_req_zone $binary_remote_addr ...
# 按用户/会话: 用 cookie 或头
limit_req_zone $cookie_userid zone=per_user:10m rate=10r/s;
```

按 IP 可能误伤 NAT 后多用户；按用户需可信标识。

### 3.3 白名单绕过限流

用 `geo` 实现内网/信任 IP 不再限流：

```nginx
geo $limited {
    default 1;
    192.168.0.0/16 0;
    10.0.0.0/8    0;
}
server {
    location /api/ {
        limit_req zone=req_per_ip burst=5 nodelay if=$limited;
    }
}
```

`if=$limited` 值为 0 时跳过限流。

---

## 四、关键知识点总结

- **limit_req**：漏桶限速，`rate` + `burst` + `nodelay`。
- **limit_conn**：并发连接限制，防 CC。
- **limit_rate**：响应速率限速，`limit_rate_after` 前段加速。
- **allow/deny**：IP/CIDR 访问控制。
- **安全头**：X-Frame-Options、CSP、HSTS、`server_tokens off`。
- **AI 防护**：入口限流 + 白名单 + SSE 长超时。

---

## 五、实战练习

### 练习一：rate_limit.conf —— 限流与限速

**任务描述**：limit_req + burst、limit_conn、limit_rate 综合。

**运行方式**：复制到 conf.d，用 `ab` 或循环 curl 触发 503 观察限流。

### 练习二：access_control.conf —— 访问控制与安全头

**任务描述**：allow/deny 内网管理后台 + 安全响应头 + server_tokens off。

**运行方式**：加载后用 `curl -I` 观察响应头与 403/200 差异。

### 练习三：AI 接口防护综合

为 `/api/generate/` 配置限流 + SSE 长超时 + 试探性防刷。

---

## 下节预告

下一节 **Day10** 将进入 **性能调优与 AI 应用部署**：掌握 worker/连接数、sendfile/keepalive、gzip 参数与生产级配置，并落地一个 LLM 网关代理示例。