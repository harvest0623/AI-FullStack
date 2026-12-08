#!/usr/bin/env bash
# ============================================================
# 文件名称: analyze_log.sh
# 文件用途: Day08 分析 Nginx access.log
#           输出状态码分布、Top IP、Top URL、慢请求
# 用法: bash "Day08 - 日志管理/Code/analyze_log.sh" /var/log/nginx/access.log
# ============================================================
LOG=${1:-/var/log/nginx/access.log}

[ -f "$LOG" ] || { echo "日志不存在: $LOG"; exit 1; }

echo "========== 状态码分布 =========="
awk '{print $9}' "$LOG" | sort | uniq -c | sort -rn

echo
echo "========== Top 10 客户端IP =========="
awk '{print $1}' "$LOG" | sort | uniq -c | sort -rn | head -10

echo
echo "========== Top 10 请求URL =========="
awk '{print $7}' "$LOG" | sort | uniq -c | sort -rn | head -10

echo
echo "========== 4xx/5xx 错误 =========="
grep -E ' "(4[0-9][0-9]|5[0-9][0-9]) ' "$LOG" | tail -20

echo
echo "========== 慢请求($request_time > 2s, 若含该字段) =========="
# 尝试用 $msec 所在列; 若为 json 或自定义字段, 仅提示
if awk '{print $NF}' "$LOG" | grep -qE '^[0-9.]+$'; then
  awk '{if ($NF > 2) print $1, $6, $7, "time="$NF}' "$LOG" | tail -20
else
  echo "(当前格式未含可解析的耗时列，请按 log_format 调整)"
fi

echo
echo "========== 总请求量 =========="
wc -l < "$LOG"