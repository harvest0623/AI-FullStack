# Day03 - 虚拟主机与 location 匹配

> 本章节掌握 Nginx 的多站点分流与 URL 匹配机制。理解如何用多个 `server` 承接不同域名，掌握 `location` 的精确、前缀、正则匹配优先级，以及 `try_files` 的实际应用。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 多虚拟主机](#21-多虚拟主机)
  - [2.2 server_name 匹配规则](#22-server_name-匹配规则)
  - [2.3 默认 server](#23-默认-server)
  - [2.4 location 匹配优先级](#24-location-匹配优先级)
  - [2.5 匹配符：= ^~ ~ ~* 无符号](#25-匹配符-无符号)
  - [2.6 try_files](#26-try_files)
  - [2.7 实际案例组合](#27-实际案例组合)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 匹配优先级对比表](#31-匹配优先级对比表)
  - [3.2 前缀 vs 正则的取舍](#32-前缀-vs-正则的取舍)
  - [3.3 SPA 与 try_files](#33-spa-与-try_files)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **配置多 server 虚拟主机**，按域名分别托管。
2. **理解 server_name 匹配**顺序与默认 server。
3. **掌握 location 匹配优先级**：`=`、`^~`、`~`、`~*`、无符号。
4. **使用 try_files** 处理静态回退与 SPA 路由。
5. **综合配置真实站点**。

---

## 二、理论知识

### 2.1 多虚拟主机

一个 Nginx 可托管多个站点，每个 `server` 一个站点：

```nginx
# site A
server { listen 80; server_name siteA.com; root /var/www/siteA; }
# site B
server { listen 80; server_name siteB.com; root /var/www/siteB; }
```

靠 `server_name` 区分请求应落到哪个站点。

### 2.2 server_name 匹配规则

`server_name` 支持精确、通配符、正则，优先级从高到低：

1. 精确匹配：`server_name siteA.com;`
2. 前通配：`.example.com`（匹配 `www.example.com` 等）
3. 后通配：`www.*`
4. 正则：`~^www\d+\.`
5. 都要用 `server_name _;` 作为兜底默认

### 2.3 默认 server

当请求 Host 不匹配任何 `server_name` 时，落到**默认 server**：

- `listen 80 default_server;` 指定。
- 未指定时，同端口第一个 server 为默认。

常用于通用错误页或拒绝访问。

### 2.4 location 匹配优先级

对 URL 的匹配按优先级依次尝试：

```
1. 精确匹配  = /path
2. 最长前缀  ^~ /path
3. 正则匹配  ~ /路径 或 ~* 忽略大小写
4. 普通前缀  (无修饰)
```

优先级从高到低：**`=` > `^~` > 正则 > 普通前缀**。

### 2.5 匹配符：= ^~ ~ ~* 无符号

| 修饰符 | 含义 | 例子 |
| --- | --- | --- |
| `=` | 精确匹配 URL | `location = /` |
| `^~` | 最长前缀且命中后不再查正则 | `location ^~ /images/` |
| `~` | 正则匹配（区分大小写） | `location ~ \.(png|jpg)$` |
| `~*` | 正则匹配（忽略大小写） | `location ~* \.(gif|jpeg)$` |
| （无） | 普通前缀匹配 | `location /api/` |

规则：先取最长普通前缀，若有 `^~` 命中则停止；否则再按顺序跑正则，命中即用。

### 2.6 try_files

按顺序尝试文件存在性，返回第一个存在的内容或最后的重定向：

```nginx
# 优先找静态文件；找不到交给 /index.html（SPA 回退）或 404
location / {
    try_files $uri $uri/ /index.html;
}
```

`$uri` 依次替换。经典场景：SPA 前端路由（React/Vue）刷新不 404。

### 2.7 实际案例组合

```nginx
server {
    listen 80;
    server_name app.com;

    root /var/www/app/dist;      # SPA 构建产物
    index index.html;

    # API 接口正则前置
    location ~ ^/api/ {
        proxy_pass http://backend;
    }

    # 静态资源最长前缀优先
    location ^~ /assets/ {
        expires 30d;
    }

    # 兜底交给 SPA index.html
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

---

## 三、核心概念解析

### 3.1 匹配优先级对比表

| 优先级 | 语法 | 说明 |
| --- | --- | --- |
| 1 | `location = /path` | 精确匹配，最快 |
| 2 | `location ^~ /path/` | 最长前缀，命中即止 |
| 3 | `location ~ regex` / `~*` | 正则，按顺序第一个命中 |
| 4 | `location /path/` | 普通前缀匹配 |

实际执行：`=`(全等) → 最长前缀（若带 `^~` 则停）→ 正则（命中即停）→ 普通最长前缀。

### 3.2 前缀 vs 正则的取舍

- 前缀匹配快、可读性好，适合目录级 `/api/`、`/assets/`。
- 正则灵活，适合按扩展名/特征，如 `\.(gif|jpg)$`。
- 尽量用前缀 + `^~`，正则数量越多匹配越慢。

### 3.3 SPA 与 try_files

```nginx
location / {
    try_files $uri $uri/ /index.html;
}
```

- 用户访问 `/about` 时磁盘没有 `about`，回退到 `/index.html`，由前端路由渲染。
- 静态真实文件（如 `logo.png`）则直接返回文件，不冲突。

---

## 四、关键知识点总结

- **多 server**：一个 Nginx 多站点，靠 server_name 区分。
- **server_name**：精确 > 通配 > 正则 > `_` 兜底。
- **default_server**：未匹配 Host 的兜底站点。
- **location 优先级**：`=` > `^~` > 正则 > 普通前缀。
- **try_files**：按序尝试文件，SPA/静态回退利器。

---

## 五、实战练习

### 练习一：multi_vhost.conf —— 多虚拟主机

**任务描述**：托管 siteA/siteB 两个域名站点。

**运行方式**：复制到 conf.d，配 hosts 后访问两个域名验证。

```bash
sudo cp "Day03 - 虚拟主机与location/Code/multi_vhost.conf" /etc/nginx/conf.d/
sudo nginx -t && sudo systemctl reload nginx
# hosts 加:  127.0.0.1 sitea.test siteb.test  后 curl
```

### 练习二：location_rules.conf —— 匹配优先级演示

**任务描述**：为不同 URL 绑定 `= / ^~ ~` 返回区分标识，验证命中顺序。

**运行方式**：`curl -I http://127.0.0.1:9090/`、`/images/a.png`、`/about.html` 观察。

### 练习三：SPA 配置实战

把练习一的某站点改为 SPA（dist + try_files）结构，验证前端路由刷新不 404。

---

## 下节预告

下一节 **Day04** 将进入 **反向代理**：掌握 `proxy_pass` 转发、Header 透传、WebSocket 与 SSE 流式转发（直接服务于 AI 接口对接）。