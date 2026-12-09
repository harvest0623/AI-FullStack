# Day10 - 性能调优与 AI 应用部署

> 本章节是 Nginx 模块的收官实战。掌握 worker/连接数等核心性能参数、sendfile/keepalive/gzip 优化，沉淀一份可直接用于生产的高性能配置，并落地一个基于 Nginx 的 LLM 网关（SSE 流式 + 负载均衡 + 限流）示例。

---

## 目录

- [一、学习目标](#一学习目标）
- [二、理论知识](#二理论知识）
  - [2.1 核心性能参数 worker_processes](#21-核心性能参数-worker_processes）
  - [2.2 worker_connections 与事件模型](#22-worker_connections-与事件模型）
  - [2.3 sendfile / tcp_nopush / tcp_nodelay](#23-sendfile--tcp_nopush--tcp_nodelay）
  - [2.4 keepalive_timeout 与连接保持](#24-keepalive_timeout-与连接保持）
  - [2.5 系统层面优化](#25-系统层面优化）
  - [2.6 生产级配置模板](#26-生产级配置模板）
  - [2.7 LLM 网关实战](#27-llm-网关实战）
- [三、核心概念解析](#三核心概念解析）
  - [3.1 性能调优主要素](#31-性能调优主要素）
  - [3.2 指标监控与看板](#32-指标监控与看板）
  - [3.3 常见瓶颈与排查](#33-常见瓶颈与排查）
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）
- [六、模块总结](#六模块总结）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **调整 worker 与连接数**匹配机器规格。
2. **启用 sendfile/keepalive/gzip** 优化 I/O。
3. **产出生产级 nginx.conf**。
4. **搭建 LLM 网关**：SSE 流式 + 多后端负载 + 限流。
5. **监控与排查性能问题**。

---

## 二、理论知识

### 2.1 核心性能参数 worker_processes

```nginx
worker_processes auto;      # 通常 = CPU 核数, auto 自动检测

worker_rlimit_nofile 65535; # 每个进程最大文件句柄(系统可打开文件数)
```

- 每个 worker 是单进程事件循环，`auto` 按核数生成，避免 CPU 争抢与上下文切换。
- 太多反而劣化，一般不过核数。

### 2.2 worker_connections 与事件模型

```nginx
events {
    worker_connections 10240;   # 每 worker 最大并发连接
    use epoll;                  # Linux 高效复用模型(自动, 可不写)
    multi_accept on;            # 一次 accept 多个连接
}
```

- 总并发 ≈ `worker_processes × worker_connections / 2`（读写各算连接）。
- 高并发需同时调大系统 `ulimit`。

### 2.3 sendfile / tcp_nopush / tcp_nodelay

```nginx
sendfile on;            # 内核零拷贝发送文件, 静态资源提速
tcp_nopush on;          # 积累到一定量再发(与 sendfile 搭配)
tcp_nodelay on;         # 关闭 Nagle, 低延迟(SSE/WebSocket 友好)
```

- `sendfile`：静态文件直接从内核发，不经过用户态。
- `tcp_nopush` 配合 sendfile 打包发送。
- `tcp_nodelay` 适合实时/小包场景。

### 2.4 keepalive_timeout 与连接保持

```nginx
keepalive_timeout 65;         # 客户端到 Nginx 长连接超时
keepalive_requests 1000;      # 单个长连接最多请求数
```

- 客户端长连接减少三次握手。
- 上游长连接用 upstream `keepalive` 指令（见 Day05）。

### 2.5 系统层面优化

```bash
# 系统文件句柄上限
echo "ulimit -n 65535" >> /etc/security/limits.conf
# 内核网络参数(/etc/sysctl.conf 片段)
fs.file-max = 2097152
net.ipv4.ip_local_port_range = 1024 65535
net.core.somaxconn = 65535
# 生效
sysctl -p
```

- 提升 `somaxconn`/`backlog`，避免高并发下 accept 队列溢出。

### 2.6 生产级配置模板

完整的 `nginx.conf`（见练习 nginx.production.conf），关键项：worker、events、gzip、日志、静态缓存、反代、keepalive、安全头。

### 2.7 LLM 网关实战

用 Nginx 聚合多个 LLM 后端并做流式/负载/限流：

```
客户端 → Nginx(LLM 网关) → LLM 后端集群(多实例/多模型)
         · SSE 流式透传
         · upstream 负载均衡
         · limit_req 防刷
         · 认证校验(User-Agent/Token header)
```

```nginx
upstream llm_servers {
    least_conn;
    server 10.0.0.1:8000;   # vLLM / ollama 实例
    server 10.0.0.2:8000;
    keepalive 32;
}

location /v1/chat/completions {
    limit_req zone=llm burst=2 nodelay;
    proxy_pass http://llm_servers;
    proxy_buffering off;      # 流式 SSE
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_read_timeout 300s;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

可对接 OpenAI 兼容接口，配合一个入口统一鉴权与限流。

---

## 三、核心概念解析

### 3.1 性能调优主要素

| 项 | 关键指令 |
| --- | --- |
| 进程数 | `worker_processes auto` |
| 并发连接 | `worker_connections`、`ulimit` |
| 静态文件 | `sendfile`、`open_file_cache` |
| 压缩 | `gzip on`、`gzip_types` |
| 连接复用 | `keepalive`、`proxy_http_version 1.1` |
| 低延迟 | `tcp_nodelay` |

### 3.2 指标监控与看板

- `nginx -T` 查看最终生效配置。
- `nginx -s signal`/`nginx_status` 模块（`stub_status`）提供连接统计。
- 外部监控：Prometheus + `nginx-prometheus-exporter`、goaccess 日志报表。

```nginx
location /nginx_status {
    stub_status on;      # 需要 --with-http_stub_status_module
    allow 127.0.0.1; deny all;
}
```

### 3.3 常见瓶颈与排查

| 症状 | 排查 |
| --- | --- |
| 大量 502/503 | 后端不可用/超时/限流，看 error.log |
| 高延迟 | 用 `$request_time` 与 `$upstream_response_time` 定位 |
| 连接被拒 | `worker_connections`/`ulimit`/`somaxconn` 不足 |
| 内存暴涨 | worker 过多、proxy_buffer 过大 |

---

## 四、关键知识点总结

- **worker**：进程数 = 核数，`worker_connections` 决定并发。
- **sendfile/keepalive/gzip**：静态加速、连接复用、压缩。
- **系统参数**：`ulimit`、`somaxconn`、`fs.file-max`。
- **生产模板**：nofile + events + http 优化 + 缓存 + 安全头。
- **LLM 网关**：SSE 流式 + least_conn + 限流 + 鉴权。
- **监控**：`stub_status`、error.log、`$request_time`。

---

## 五、实战练习

### 练习一：nginx.production.conf —— 生产级主配置

**任务描述**：一套可投入生产的完整 nginx.conf。

**运行方式**：`nginx -t -c` 校验，或替换 `/etc/nginx/nginx.conf` 后 reload。

### 练习二：llm_gateway.conf —— LLM 网关

**任务描述**：upstream + SSE 流式 + 限流 + 鉴权的 AI 网关。

**运行方式**：复制到 conf.d，配合 vLLM/Ollama 或本地 SSE 服务验证。

### 练习三：nginx_status.conf —— 监控状态页

**任务描述**：开启 stub_status，访问 `/nginx_status` 查看连接指标。

---

## 六、模块总结

恭喜完成 Nginx 模块！你已掌握：

- **入门**：环境安装、配置层级、静态托管、location 匹配。
- **进阶**：反向代理、负载均衡、HTTPS、动静分离与缓存。
- **工程**：日志管理、限流限速与安全加固。
- **实战**：性能调优参数、生产配置模板、LLM 网关部署。

下一步可学习 **Docker**（容器编排 Nginx+后端+DB），或 **Kubernetes（Ingress Controller）** 作更高层网关，也可进入 **Node/NestJS 部署**深入应用侧配合。

---

## 下节预告

Nginx 模块到此结束。接下来可选 **Docker**、**Kubernetes**、**Node/NestJS 部署** 等后续板块，构建完整的 AI 全栈网关与基础设施能力。