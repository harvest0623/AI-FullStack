# Day01 - 简介与环境安装

> 本章节从「Nginx 到底是什么」出发，理解它为何成为最流行的 Web/反代服务器，掌握包管理与编译两种安装方式、目录结构、进程模型，以及最常用的启动/停止/重载与配置校验命令。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 Nginx 是什么](#21-nginx-是什么)
  - [2.2 Nginx vs Apache](#22-nginx-vs-apache)
  - [2.3 进程架构与事件模型](#23-进程架构与事件模型)
  - [2.4 安装方式](#24-安装方式)
  - [2.5 目录结构](#25-目录结构)
  - [2.6 启动/停止/重载](#26-启动停止重载)
  - [2.7 配置校验 nginx -t](#27-配置校验-nginx--t)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 配置文件层级](#31-配置文件层级)
  - [3.2 master 与 worker 进程](#32-master-与-worker-进程)
  - [3.3 reload 与 restart 的区别](#33-reload-与-restart-的区别)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **描述 Nginx 本质**与其在体系中的位置。
2. **对比 Nginx 与 Apache** 的差异与选型。
3. **安装 Nginx**：Ubuntu/Debian 包管理或源码编译。
4. **理解进程模型**：master / worker 与事件驱动。
5. **掌握常用管理命令**：启动、停止、重启、reload、`nginx -t`。
6. **读懂目录结构**：配置目录、日志、新建 conf.d 站点。

---

## 二、理论知识

### 2.1 Nginx 是什么

Nginx 是一个**高性能、高并发的 Web 服务器与反向代理服务器**，由 Igor Sysoev 开发。它同时扮演：

- 静态 Web 服务器（托管 HTML/CSS/JS/图片）
- 反向代理（把请求转发给后端应用）
- 负载均衡器（分发流量到多台后端）
- HTTP 缓存 / 网关（缓存与安全防线）

它的低内存占用与高并发性能（C10K）让它成为主流，全球约 1/3 网站使用。

### 2.2 Nginx vs Apache

| 维度 | Nginx | Apache |
| --- | --- | --- |
| 并发模型 | 事件驱动、单进程多连接 | 每连接一进程/线程 |
| 高并发 | 极强、占用小 | 较弱、资源占用大 |
| 静态文件 | 高效 | 一般 |
| 动态模块 | 编译期 | 动态加载（模块多） |
| .htaccess | 不支持 | 支持（目录级配置） |
| 反代/负载 | 强大原生 | 需模块 |

结论：现代高并发 Web/反代场景优先 Nginx，传统复杂目录配置且用 Apache。

### 2.3 进程架构与事件模型

```
┌─────────────────────────────────────────┐
│   master 进程（主，root，监控）          │
│   读取配置 / 管理工作进程 / 信号处理      │
├─────────────────────────────────────────┤
│ worker 进程   worker 进程 ...  worker    │
│ 处理连接事件、接收请求、响应              │
└─────────────────────────────────────────┘
```

- 一个 **master**：以 root 启动，负责开启 worker、接收信号、reload。
- 多个 **worker**：实际处理请求。基于 **事件驱动（epoll/kqueue）**，每个 worker 可并发处理成千上万连接，无需为每个连接开线程。

优点：进程少、切换少、内存占用低，天然适合高并发长连接（如 SSE、WebSocket）。

### 2.4 安装方式

**方式一：包管理器（推荐，Debian/Ubuntu）**

```bash
sudo apt update
sudo apt install -y nginx
nginx -v
```

**方式二：源码编译（可定制模块）**

```bash
sudo apt install -y build-essential libpcre3-dev libssl-dev zlib1g-dev
wget https://nginx.org/download/nginx-1.26.2.tar.gz
tar xzf nginx-1.26.2.tar.gz && cd nginx-1.26.2
./configure --with-http_ssl_module --with-stream
make -j4
sudo make install
```

**方式三：Docker（隔离最干净）**

```bash
docker run -d --name nginx -p 80:80 nginx:latest
```

### 2.5 目录结构

Debian 系包安装后的常见结构：

```
/etc/nginx/
├── nginx.conf              # 主配置文件
├── conf.d/                 # 自定义配置目录
├── sites-available/        # 站点定义(可用)
├── sites-enabled/          # 站点定义(启用,符号链接)
├── snippets/               # 可复用的配置片段
└── modules-enabled/        # 模块
/var/log/nginx/             # access.log / error.log
/usr/share/nginx/html/      # 默认网站根目录
```

`nginx.conf` 顶部或 `include` 掉 conf.d / sites-enabled 中的其他配置文件。

### 2.6 启动/停止/重载

```bash
sudo systemctl start nginx    # 启动
sudo systemctl enable nginx   # 开机自启
sudo systemctl status nginx   # 查看状态
sudo systemctl restart nginx  # 重启(中断连接)
sudo systemctl reload nginx   # 重载配置(不断连接)
```

或 `nginx -s stop`/`reopen`（命令行信号）。

### 2.7 配置校验 nginx -t

每次改配置后先校验，避免 reload 出问题：

```bash
nginx -t
# 应输出: syntax is ok  /  test is successful
nginx -t -c /path/to/nginx.conf   # 指定配置文件
```

校验通过后再 reload 生效。

---

## 三、核心概念解析

### 3.1 配置文件层级

配置按**作用域嵌套**组织，指令继承自外层：

```
main（全局）
└── events { }
└── http {
      ├── server { }       # 每个 server = 一个虚拟站点/端口
      │     └── location { }
      └── upstream { }
}
```

- **main**：全局，如 `worker_processes`、`user`。
- **events**：连接模型，如 `worker_connections`。
- **http**：HTTP 相关，绝大多数指令都在此层级。
- **server**：虚拟主机（监听端口 + server_name）。
- **location**：URL 匹配规则，细化处理。

### 3.2 master 与 worker 进程

- **master**：root 启动，读配置、派发 worker、处理信号。
- **worker**：实际处理请求，不绑定端口监听之外的职责。
- 调整 `worker_processes`（通常 = CPU 核数）与 `worker_connections`（连接数）提升并发承载。

### 3.3 reload 与 restart 的区别

- **reload**：重读配置，**优雅平滑**，已有连接不受影响，推荐。
- **restart**：完全停止再启动，会中断所有现网连接，尽量少用。
- 日常改配置用 `nginx -s reload` 或 `systemctl reload`。

---

## 四、关键知识点总结

- **Nginx**：高性能 Web / 反向代理 / 负载均衡 / 缓存 / 网关。
- **事件驱动** + master/worker 进程模型支撑高并发。
- **安装**：包管理最简、源码可定制、Docker 隔离。
- **目录**：`nginx.conf`、`conf.d`、`sites-*`、`/var/log/nginx`。
- **管理命令**：start/stop/restart/reload/`nginx -t`。
- **配置层级**：main > events > http > server > location。

---

## 五、实战练习

### 练习一：install_debian.sh —— 安装与验证

**任务描述**：apt 安装 Nginx，启动并校验配置，访问默认页。

**运行方式**

```bash
bash "Day01 - 简介与环境安装/Code/install_debian.sh"
```

### 练习二：test_commands.sh —— 常用管理命令演示

**任务描述**：演示 `nginx -t`、systemctl status、curl 验证、查看目录。

**运行方式**

```bash
bash "Day01 - 简介与环境安装/Code/test_commands.sh"
```

### 练习三：自己动手

写一个最简单的 `nginx.conf`（listen 80、一个 server、根目录打印 "Hello Nginx"），reload 后用 `curl` 验证。

---

## 下节预告

下一节 **Day02** 将进入 **静态资源与站点配置**：理解 http/server/location 层级，配置一个完整的静态网站，掌握 `root`、`index`、MIME 与别名。