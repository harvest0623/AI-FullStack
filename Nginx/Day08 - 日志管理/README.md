# Day08 - 日志管理

> 本章节掌握 Nginx 日志能力。理解 access_log 与 error_log，学会自定义 `log_format`、按天切割日志，并用常用命令从日志定位问题与性能瓶颈（如慢请求、状态码分布、IP 统计）。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识）
  - [2.1 access_log 与 error_log](#21-access_log-与-error_log)
  - [2.2 log_format 自定义格式](#22-log_format-自定义格式)
  - [2.3 常用日志变量](#23-常用日志变量)
  - [2.4 按天切割日志](#24-按天切割日志)
  - [2.5 条件日志与取消日志](#25-条件日志与取消日志)
  - [2.6 日志分析命令](#26-日志分析命令)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 慢请求定位 $request_time](#31-慢请求定位-request_time)
  - [3.2 buffer 缓冲减小写日志影响](#32-buffer-缓冲减小写日志影响）
  - [3.3 日志与安全(误写敏感信息)](#33-日志与安全误写敏感信息）
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习）

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **配置 access_log 与 error_log**。
2. **自定义 log_format** 记录关键字段。
3. **按天切割**日志并保留周期。
4. **用命令分析**：状态码分布、来源 IP、慢请求。
5. **定位问题**：从 error_log 排查配置/转发错误。

---

## 二、理论知识

### 2.1 access_log 与 error_log

```nginx
http {
    log_format main '$remote_addr ...';
    access_log /var/log/nginx/access.log main;
    error_log  /var/log/nginx/error.log warn;
}
```

- `access_log`：记录每个请求；可在 http/server/location 层级分别覆盖。
- `error_log`：记录错误与告警，级别 debug/info/notice/warn/error/crit。

### 2.2 log_format 自定义格式

```nginx
log_format json escape=json '{'
    '"time":"$time_local",'
    '"ip":"$remote_addr",'
    '"method":"$request_method",'
    '"uri":"$request_uri",'
    '"status":$status,'
    '"req_time":$request_time,'
    '"bytes":$body_bytes_sent'
 '}';

access_log /var/log/nginx/access.jsonl json;
```

可定义多种格式（如 `main`、`json`），不同 server 用不同格式。

### 2.3 常用日志变量

| 变量 | 含义 |
| --- | --- |
| `$remote_addr` | 客户端 IP（或反代后取 XFF 的真实 IP） |
| `$request` | 请求行（方法 路径 协议） |
| `$request_uri` | 完整请求 URI |
| `$status` | 响应状态码 |
| `$request_time` | 请求处理耗时（秒） |
| `$upstream_response_time` | 后端响应耗时 |
| `$bytes_sent`/`$body_bytes_sent` | 发送字节数 |
| `$http_user_agent`、`$http_referer` | UA、来源 |
| `$scheme` | http/https |

### 2.4 按天切割日志

Nginx 无内置切割，用 Logrotate 或定时复制 + `reopen`：

**方式一：logrotate（推荐）**

```
# /etc/logrotate.d/nginx
/var/log/nginx/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 root adm
    sharedscripts
    postrotate
        [ -f /run/nginx.pid ] && kill -USR1 `cat /run/nginx.pid`
    endscript
}
```

**方式二：手动**

```bash
mv /var/log/nginx/access.log /var/log/nginx/access_$(date +%F).log
nginx -s reopen    # 重新打开日志文件(USR1)
```

### 2.5 条件日志与取消日志

```nginx
# 只记录部分(如非静态)或用 map 控制
location /assets/ {
    access_log off;                    # 静态资源不记日志省 IO
}
# 条件日志(配合 if/map)
map $status $log_errors {
    default 0;
    5xx     1;
}
server {
    access_log /var/log/nginx/error_5xx.log combined if=$log_errors;
}
```

### 2.6 日志分析命令

```bash
# 状态码分布
awk '{print $9}' /var/log/nginx/access.log | sort | uniq -c | sort -rn

# Top 10 访问 IP
awk '{print $1}' /var/log/nginx/access.log | sort | uniq -c | sort -rn | head -10

# 慢请求(q=后面的 ≤ 9 表示 request_time 字段按列定位)
awk '{if ($NF > 3) print}' /var/log/nginx/access.log | tail -20

# grep 4xx/5xx
grep -E '" (4|5)[0-9][0-9] ' /var/log/nginx/access.log | tail

# 查看最近错误
tail -f /var/log/nginx/error.log
```

配合 goaccess 等可做可视化报表。

---

## 三、核心概念解析

### 3.1 慢请求定位 $request_time

- `$request_time` 含 Nginx 与后端处理总时长，背压/后端慢会升高。
- `$upstream_response_time` 单独看后端耗时。
- 新增自定义格式含 `$request_time`，再按列筛选找出慢请求。

```nginx
log_format body '$remote_addr "$request" $status $request_time '
               'up=$upstream_response_time';
```

### 3.2 buffer 缓冲减小写日志影响

写日志会消耗 IO，生产可配置缓冲减少磁盘调用：

```nginx
access_log /var/log/nginx/access.log main buffer=32k flush=5s;
```

`buffer` 攒内存到大小再写，`flush` 最长间隔强制落盘。

### 3.3 日志与安全（误写敏感信息）

- 注意不要在 `$request`/`$args` 里记录 token、密码、API Key 等。
- 若必须记录请求参数，务必打码或脱敏，避免日志泄露凭据。
- 日志文件权限与归属 `adm` 组，避免普通用户读取。

---

## 四、关键知识点总结

- **access_log/error_log**：两级日志体系。
- **log_format**：自定义格式，支持 JSON。
- **关键变量**：`$request_time`、`$upstream_response_time`、`$status`、`$remote_addr`。
- **按天切割**：logrotate + `nginx -s reopen`（USR1）。
- **条件日志**：`access_log ... if=$var`、`access_log off`。
- **分析**：awk/sort/unip 统计状态码、IP、慢请求。
- **安全**：日志脱敏、控制权限。

---

## 五、实战练习

### 练习一：log_format.conf —— 自定义日志格式

**任务描述**：定义 main 与 json 两种格式并应用。

**执行方式**：复制到 conf.d，reload，请求后查看日志文件输出。

### 练习二：logrotate_nginx —— 按天切割

**任务描述**：配置 logrotate 每日切割并保留 30 天。

**执行方式**

```bash
sudo cp "Day08 - 日志管理/Code/logrotate_nginx" /etc/logrotate.d/nginx
sudo logrotate -d /etc/logrotate.d/nginx   # 试运行
```

### 练习三：analyze_log.sh —— 日志分析

**任务描述**：用一个脚本输出状态码分布、TopIP、慢请求。

**运行方式**

```bash
bash "Day08 - 日志管理/Code/analyze_log.sh" /var/log/nginx/access.log
```

---

## 下节预告

下一节 **Day09** 将进入 **限流限速与安全加固**：掌握 limit_req 漏桶限流、limit_conn 连接数限制、limit_rate 限速、访问控制与安全响应头。