# Day02 - 静态资源与站点配置

> 本章节掌握 Nginx 静态服务能力。理解配置层级（http/server/location）的嵌套与继承，学会用 `root`、`index`、`alias`、MIME 配置一个完整的静态网站，并处理默认站点。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 配置文件的层级](#21-配置文件的层级)
  - [2.2 server 块：虚拟站点](#22-server-块虚拟站点)
  - [2.3 root、index、listen](#23-rootindexlisten)
  - [2.4 MIME 类型](#24-mime-类型)
  - [2.5 directory 与 default_type](#25-directory-与-default_type)
  - [2.6 location 与 alias](#26-location-与-alias)
  - [2.7 默认站点与 include](#27-默认站点与-include)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 root vs alias](#31-root-vs-alias)
  - [3.2 配置继承规则](#32-配置继承规则)
  - [3.3 目录列表 autoindex](#33-目录列表-autoindex)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **理解配置层级**与指令的继承。
2. **配置 server 块**：监听端口、server_name、root。
3. **静态文件服务**：root + index + MIME 正常返回。
4. **区分 root 与 alias** 的路径语义。
5. **组织配置文件**：include、conf.d、sites-enabled。

---

## 二、理论知识

### 2.1 配置文件的层级

Nginx 配置基于**嵌套指令块**，指令有各自的作用域：

```
main
└── events { worker_connections 1024; }
└── http {
      include mime.types;
      server {
        listen 80;
        server_name example.com;
        root /var/www/site;
        location / { index index.html; }
      }
    }
```

一般在 `http` 内可写多个 `server`，每个 `server` 是一个虚拟站点。

### 2.2 server 块：虚拟站点

`server` 定义「监听端口 + 域名 + 站点根」的集合：

```nginx
server {
    listen 80;
    server_name example.com www.example.com;
    root /var/www/site;
    index index.html;
}
```

`server_name` 用于匹配域名，未匹配时的默认 server 处理请求。

### 2.3 root、index、listen

```nginx
listen       80;                  # 监听端口
server_name  example.com;         # 虚拟主机名
root         /var/www/site;       # 站点根目录
index        index.html index.htm;# 默认首页顺序
```

当请求 `/about.html` 时，Nginx 拼接为 `/var/www/site/about.html`。

### 2.4 MIME 类型

`mime.types` 把扩展名映射到 `Content-Type`。在主配置 http 层 `include`：

```nginx
http {
    include      mime.types;
    default_type application/octet-stream;
}
```

未识别类型回退到 `default_type`。

### 2.5 directory 与 default_type

```nginx
location /assets/ {
    default_type  application/json;   # 该目录默认响应类型
}
```

### 2.6 location 与 alias

`location` 匹配 URL，`alias` 把 URL 映射到**另一目录**（保留配置前缀之外部分）：

```nginx
# URL /images/logo.png → /data/img/logo.png
location /images/ {
    alias /data/img/;
}

location / {                      # 全站匹配
    try_files $uri $uri/ =404;    # 找不到则 404
}
```

### 2.7 默认站点与 include

- Debian 系 `sites-available/` 放站点定义，用符号链接到 `sites-enabled/`。
- `http` 层 `include /etc/nginx/sites-enabled/*;` 加载所有站点。
- 无匹配 server_name 的请求落到**默认 server**（首个或 `default_server`）。

---

## 三、核心概念解析

### 3.1 root vs alias

| 指令 | 行为 | 示例 |
| --- | --- | --- |
| root | URL 全路径拼到 root | `/images/logo.png` + root `/data` → `/data/images/logo.png` |
| alias | 替换 location 前缀 | `/images/` alias `/data/img/` → `/data/img/logo.png` |

`alias` 常配合具体 location 使用，路径替换更精确。

### 3.2 配置继承规则

- `server` 内的 `root` 等会**继承自 http（或无则默认）**。
- `location` 内可覆盖 server 的指令。
- 未在子级定义则使用父级值，因此可把公共配置放上层。

### 3.3 目录列表 autoindex

```nginx
location /download/ {
    autoindex on;      # 开启目录浏览
    autoindex_exact_size off;
    autoindex_format html;
}
```

一般生产**关闭**（`off`）以安全。

---

## 四、关键知识点总结

- **层级**：http > server > location，指令可继承。
- **server**：listen + server_name + root + index。
- **root**：URL 完整拼接到根目录。
- **alias**：替换 location 前缀到另一路径。
- **MIME**：`include mime.types` + `default_type`。
- **include**：拆分管理多个站点配置文件。

---

## 五、实战练习

### 练习一：static_site.conf —— 完整静态站点

**任务描述**：配置一个静态站点，root/index/MIME 正常。

**运行方式**：复制到 `/etc/nginx/conf.d/static_site.conf` 后 `nginx -t`、`reload`。

```bash
sudo cp "Day02 - 静态资源与站点配置/Code/static_site.conf" /etc/nginx/conf.d/
sudo mkdir -p /var/www/site/assets
sudo nginx -t && sudo systemctl reload nginx
```

### 练习二：alias_autoindex.conf —— alias 与目录列表

**任务描述**：用 alias 映射图片目录，并演示 autoindex 目录浏览。

**运行方式**：同上加载，访问 `/images/`、`/download/` 验证。

### 练习三：尝试

创建 `index.html`，调整 root，观察 `curl -I` 返回的 `Content-Type`；再对比 root 与 alias 的路径差异。

---

## 下节预告

下一节 **Day03** 将进入 **虚拟主机与 location 匹配**：掌握多 server 按域名分流，以及 location 的精确/前缀/正则匹配优先级与 `try_files`。