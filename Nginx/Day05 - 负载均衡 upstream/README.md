# Day05 - 负载均衡 upstream

> 本章节掌握 Nginx 负载均衡。理解 `upstream` 后端组定义，掌握加权轮询、最少连接、IP Hash、一致性 Hash 等调度算法，以及健康检查、失败重试与上游长连接优化——支撑高并发 AI 推理与后端横向扩展。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 什么是负载均衡](#21-什么是负载均衡)
  - [2.2 upstream 基础](#22-upstream-基础)
  - [2.3 调度算法](#23-调度算法)
  - [2.4 加权配置](#24-加权配置)
  - [2.5 失败重试与超时](#25-失败重试与超时)
  - [2.6 被动健康检查](#26-被动健康检查)
  - [2.7 上游长连接 keepalive](#27-上游长连接-keepalive)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 调度算法对比表](#31-调度算法对比表）
  - [3.2 一致性 Hash 保 session](#32-一致性-hash-保-session）
  - [3.3 被动 vs 主动健康检查](#33-被动-vs-主动健康检查）
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **定义 upstream 后端组**。
2. **使用各调度算法**：轮询、加权、最小连接、IP Hash、一致性 Hash。
3. **配置失败重试与超时策略**。
4. **理解健康检查**与故障转移。
5. **配置上游长连接**提升吞吐。

---

## 二、理论知识

### 2.1 什么是负载均衡

把流量分摊到**多个后端服务器**，提升整体并发能力与可用性。Nginx 在 `proxy_pass` 指向 `upstream` 组时自动做负载分配。

```
客户端 → Nginx(负载均衡) → 后端1 / 后端2 / 后端3...
```

### 2.2 upstream 基础

```nginx
upstream my_backend {
    server 10.0.0.1:3000;
    server 10.0.0.2:3000;
    server 10.0.0.3:3000;
}
server {
    location /api/ { proxy_pass http://my_backend; }
}
```

`proxy_pass http://my_backend;` 指向组名，求情自动分发到组内服务器。

### 2.3 调度算法

```nginx
upstream app {
    least_conn;                 # 最少连接
    server 10.0.0.1:3000;
    server 10.0.0.2:3000;
}

upstream session_sticky {
    ip_hash;                    # 按客户端 IP 哈希，同一 IP 固定后端(保 session)
    server 10.0.0.1:3000;
    server 10.0.0.2:3000;
}

upstream consistent {
    hash $request_uri;          # 一致性哈希(如三分区缓存、LLM 会话)
    server 10.0.0.1:3000;
    server 10.0.0.2:3000;
}
```

- 轮询（默认）：依次分发。
- `least_conn`：发给当前连接最少的。
- `ip_hash`：同一 IP 恒定后端（会话粘性）。
- `hash <key>`：按 key 哈希，`consistent` 一致性哈希，server 增减影响最小。

### 2.4 加权配置

```nginx
upstream app {
    server 10.0.0.1:3000 weight=3;    # 承担 3 倍流量
    server 10.0.0.2:3000 weight=1;
}
```

`weight` 越大被选中概率越高，适合不同性能的机器。

### 2.5 失败重试与超时

```nginx
upstream app {
    server 10.0.0.1:3000 max_fails=3 fail_timeout=30s;
    server 10.0.0.2:3000;
}

location /api/ {
    proxy_pass http://app;
    proxy_connect_timeout 5s;
    proxy_next_upstream error timeout http_502;  # 失败转另一台
    proxy_next_upstream_tries 3;                 # 最多重试次数
}
```

- `max_fails`/`fail_timeout`：某 server 连续失败达到阈值后标记不可用一段时间。
- `proxy_next_upstream`：出错时尝试下一台后端。

### 2.6 被动健康检查

Nginx 免费版只有**被动健康检查**：通过是否真的请求该 server 来判断其可用性。`max_fails`+`fail_timeout` 即被动检查。

要主动发送请求探测（能提前剔除故障机），需 Nginx Plus 或用第三方模块（nginx_upstream_check_module）。

### 2.7 上游长连接 keepalive

默认 Nginx 用短连接连后端，开销大。用 `keepalive` 建立后端连接池：

```nginx
upstream app {
    server 10.0.0.1:3000;
    server 10.0.0.2:3000;
    keepalive 32;                # 空闲长连接数量
}
location /api/ {
    proxy_pass http://app;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
}
```

`keepalive` 指令定义连接池大小，配合 `proxy_http_version 1.1` 生效，大幅降低 TCP 握手开销。

---

## 三、核心概念解析

### 3.1 调度算法对比表

| 算法 | 适用 | 特点 |
| --- | --- | --- |
| 轮询（默认） | 通用 | 均分，简单 |
| weight（加权） | 机器性能不均 | 按权重分配 |
| least_conn | 请求耗时差异大 | 补最短队 |
| ip_hash | 需会话粘性 | 同一 IP 恒定后端 |
| hash + consistent | 缓存/一致性 | 增减节点影响小 |

### 3.2 一致性 Hash 保 session

- 普通 hash 减节点会导致大部分 key 重新映射。
- `consistent` 一致性哈希，节点增减仅影响少量 key，适合「按用户/会话固定后端」且后端会扩容缩容的场景（如 LLM 会话上下文缓存）。

### 3.3 被动 vs 主动健康检查

- **被动**：只在收到请求且失败时标记，无法提前发现问题（免费版）。
- **主动**：周期主动 ping `proxy_ignore_client_abort`/HTTP 探测，及时发现故障（Plus/三方模块）。

---

## 四、关键知识点总结

- **upstream**：后端组，`proxy_pass http://组名`。
- **调度算法**：轮询、weight、least_conn、ip_hash、hash(consistent)。
- **可用性**：`max_fails` + `fail_timeout`（被动健康检查）。
- **重试**：`proxy_next_upstream` 错误转后继。
- **长连接**：`keepalive N` + `proxy_http_version 1.1`。

---

## 五、实战练习

### 练习一：upstream_lb.conf —— 负载均衡基础

**任务描述**：配一个 upstream 组 + 轮询/加权分支，反代多个本地端口。

**运行方式**：复制到 conf.d，起 2 个后端端口，curl 多次观察分发。

### 练习二：upstream_sticky.conf —— 会话粘性与一致性 Hash

**任务描述**：ip_hash 与 consistent hash 配置演示。

**运行方式**：加载后用固定 IP/URL 访问，观察是否恒定同一后端。

### 练习三：起两个 Node 后端验证

提供 `lb_server.js`（带端口与进程号响应），配合 Nginx 多后端验证分发效果。

---

## 下节预告

下一节 **Day06** 将进入 **HTTPS 与证书**：掌握证书原理、自签证书、`ssl_certificate` 配置、HTTP→HTTPS 跳转与 HTTP/2。