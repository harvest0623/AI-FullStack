# Day07 - 动静分离与缓存

> 本章节掌握 Nginx 的加速策略。理解动静分离架构，学会浏览器缓存（`expires`/`Cache-Control`）、反向代理缓存（`proxy_cache`）与 gzip 压缩，让前端静态资源与后端响应都显著提速。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识）
  - [2.1 动静分离架构](#21-动静分离架构)
  - [2.2 浏览器缓存 expires / Cache-Control](#22-浏览器缓存-expires--cache-control）
  - [2.3 proxy_cache 反向代理缓存](#23-proxy_cache-反向代理缓存)
  - [2.4 gzip 压缩](#24-gzip-压缩）
  - [2.5 open_file_cache](#25-open_file_cache）
  - [2.6 缓存分层小结](#26-缓存分层小结）
- [三、核心概念解析](#三核心概念解析）
  - [3.1 浏览器缓存 vs 代理缓存](#31-浏览器缓存-vs-代理缓存)
  - [3.2 ETag / Last-Modified 强缓存与协商](#32-etag--last-modified-强缓存与协商)
  - [3.3 proxy_cache 配置关键参数](#33-proxy_cache-配置关键参数）
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **设计动静分离**：静态交给 Nginx，动态转发后端。
2. **配置浏览器缓存**：`expires` 与 `Cache-Control`。
3. **配置 proxy_cache**：反代缓存后端响应。
4. **启用 gzip** 压缩响应体。
5. **理解缓存分层与一致性**。

---

## 二、理论知识

### 2.1 动静分离架构

- **静态资源**（图片/CSS/JS）由 Nginx 直接返回，不经过应用服务器，快且省后端资源。
- **动态接口**（API）反代给后端处理。

```nginx
location / {                     # 静态
    root /var/www/app/dist;
    index index.html;
}
location /assets/ {              # 静态资源, 长缓存
    root /var/www/app/dist; expires 30d;
}
location /api/ {                 # 动态
    proxy_pass http://backend;
}
```

### 2.2 浏览器缓存 expires / Cache-Control

控制浏览器本地缓存：

```nginx
location /assets/ {
    expires 30d;                        # ~ 发送 Expires 与 Cache-Control
    add_header Cache-Control "public, max-age=2592000";
}
location ~* \.(css|js|png|jpg|gif|ico|svg)$ {
    expires 7d;
    add_header Cache-Control "public";
}
```

- `expires 7d`：Nginx 自动生成 `Expires` 与 `Cache-Control: max-age=...`。
- 修改文件名加版本号（`app.abc123.js`）强制缓存失效。

### 2.3 proxy_cache 反向代理缓存

对后端动态响应做缓存（缓存命中免走后端）：

```nginx
http {
    proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=mycache:10m
                     max_size=1g inactive=60m use_temp_path=off;

    server {
        location /api/ {
            proxy_cache mycache;
            proxy_cache_valid 200 10m;             # 200 缓存 10 分钟
            proxy_cache_valid 404 1m;
            proxy_cache_key "$host$uri$is_args$args";   # 缓存键
            proxy_pass http://backend;
            proxy_set_header Host $host;
        }
    }
}
```

- `proxy_cache_path` 定义缓存目录与共享内存区。
- 按 URL（或自定义 key）缓存后端响应。
- 命中后 Nginx 不回源，直接返回缓存。

### 2.4 gzip 压缩

对文本类响应压缩，减少传输体积：

```nginx
gzip on;
gzip_types text/plain text/css application/json application/javascript
           text/xml application/xml image/svg+xml;
gzip_min_length 1024;     # 小于该大小的不压(太小无收益)
gzip_comp_level 5;        # 压缩级别 1-9
gzip_vary on;             # 加 Vary: Accept-Encoding
gzip_proxied any;         # 对代理响应也压缩
```

图片/视频本身已压缩，一般不 gzip。

### 2.5 open_file_cache

缓存已打开的文件句柄，减少磁盘 IO：

```nginx
open_file_cache max=1000 inactive=20s;
open_file_cache_valid 30s;
open_file_cache_min_uses 2;
```

适用于高流量的静态资源场景。

### 2.6 缓存分层小结

| 层 | 机制 | 缓存对象 |
| --- | --- | --- |
| 浏览器 | `expires`/`Cache-Control` | 静态资源、页面 |
| CDN | 边缘缓存 | 静态/部分动态 |
| Nginx | `proxy_cache` | 后端动态响应 |
| 应用层 | Redis 等 | 业务数据 |

越靠用户越近，命中最省资源。

---

## 三、核心概念解析

### 3.1 浏览器缓存 vs 代理缓存

- **浏览器缓存**：客户端本地保存，减少请求。
- **代理缓存**：Nginx 侧保存后端响应，多用户共享，减少回源。
- 两者互补：能用浏览器缓存尽量用；动态接口用代理缓存。

### 3.2 ETag / Last-Modified 强缓存与协商

- **强缓存**：`Cache-Control: max-age`，过期前不发请求。
- **协商缓存**：过期后带 `If-None-Match(ETag)` / `If-Modified-Since(Last-Modified)` 问服务器，未变返回 304。
- Nginx 默认生成 `Last-Modified`，可配 `etag on`。

### 3.3 proxy_cache 配置关键参数

- `keys_zone`：缓存 key 元数据的内存区。
- `inactive`：多久未被访问则清理。
- `max_size`：磁盘上限。
- `proxy_cache_valid <status> <time>`：不同状态码的缓存时长。
- `proxy_cache_key`：默认 `$scheme$proxy_host$request_uri`，可自定义。

---

## 四、关键知识点总结

- **动静分离**：静态 Nginx 直出，动态反代后端。
- **浏览器缓存**：`expires`/`Cache-Control`。
- **反代缓存**：`proxy_cache_path` + `proxy_cache` + `valid`。
- **gzip**：`gzip_types` 文本类压缩。
- **open_file_cache**：缓存文件句柄。
- **缓存一致性**：资源带版本号或合理 TTL。

---

## 五、实战练习

### 练习一：static_cache.conf —— 静态资源缓存

**任务描述**：对 CSS/JS/图片设置 `expires` 与 Cache-Control。

**运行方式**：复制到 conf.d，访问静态文件用 `curl -I` 观察 `Cache-Control`/`Expires`。

### 练习二：proxy_cache.conf —— 反代缓存 + gzip

**任务描述**：对 `/api/` 开启 proxy_cache，并开全局 gzip。

**运行方式**：加载后连续访问同一接口，首次与命中后耗时对比。

### 练习三：动静分离综合

结合 Day04/05 配置静态分离 + 反代 + 缓存的完整站点。

---

## 下节预告

下一节 **Day08** 将进入 **日志管理**：掌握 access_log/error_log、自定义格式、按天切割与日志分析，从日志定位问题与性能瓶颈。