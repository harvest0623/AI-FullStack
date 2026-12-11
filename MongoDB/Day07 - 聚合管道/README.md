# Day07 - 聚合管道 aggregation

> 本节目标：掌握 MongoDB 的**聚合管道(aggregation pipeline)**——把文档逐级流过一组
> 阶段(stage)，实现强大的分组统计与计算，相当于可编程的 GROUP BY + 分析链。

---

## 1. 什么是聚合管道

`aggregate(pipeline)` 里放一个**阶段数组**，文档依次经过每一段，段与段可组合：

```python
[ {"$match": {...}},          # 1 过滤
  {"$group": {...}},          # 2 分组统计
  {"$sort":  {...}},          # 3 排序
  {"$limit": n},              # 4 截断
  {"$project": {...}},        # 5 重塑字段/计算
]
```

> 顺序很重要。先 `$match` 缩小数据，再 `$group` 分组，最后排序截断——和 SQL
> 的 `WHERE + GROUP BY + ORDER BY + LIMIT` 一一对应。

---

## 2. 核心阶段

### `$match` —— 过滤
同 `find` 的筛选器，先把不满足的文档筛掉，减少后续计算。

### `$group` —— 分组
按 `_id` 分组，`_id` 常写成 `"$字段"`；对每组合并做聚合表达式：

```python
{"$group": {
   "_id": "$user",                    # 按 user 分组
   "总金额": {"$sum": "$amount"},      # 求和
   "订单数": {"$sum": 1},              # 计数
   "平均金额": {"$avg": "$amount"},    # 平均
   "最低": {"$min": "...", },         # 最小
}}
```

### `$sort` / `$limit` / `$skip`
- `$sort`: `{"字段": 1升降-1}` 排序
- `$limit`: 只保留前 N 条
- `$skip`: 跳过前 N 条

### `$project` —— 重塑字段 / 计算
选段保留字段、改字段名，或用表达式算新字段：

```python
{"$project": {"user": 1, "含税金额": {"$multiply": ["$amount", 1.1]}}}
```

---

## 3. 常用聚合表达式

| 表达式 | 说明 |
|--------|------|
| `$sum: 1` | 计数 |
| `$sum: "字段"` | 求和 |
| `$avg` / `$min` / `$max` | 平均 / 最小 / 最大 |
| `$multiply: [a, b]` | 乘法 |
| `$concat: [...]` | 拼接字符串 |

---

## 4. 经典三段式模板

"按类别取销售额 Top-N"：

```python
pipe = [
    {"$match": {"status": "已支付"}},           # 只算已支付
    {"$group": {"_id": "$类别", "金额": {"$sum": "$amount"}}},
    {"$sort": {"金额": -1}},
    {"$limit": 3},
]
```

---

## 5. 本节练习

[07-aggregation.py](Code/07-aggregation.py) 在"订单"上演示分组统计、过滤+平均、
Top-N、project 计算含税金额，并断言验证。

```bash
python "Day07 - 聚合管道/Code/07-aggregation.py"
```

---

## 6. 你要记住的三句话

1. 聚合 = 逐个阶段流水线，`$match→$group→$sort→$limit→$project` 是最常用串。
2. `$group._id` 定分组维度，`$sum/$avg/$min/$max` 做组内计算。
3. `$project` 能重塑字段并算新值，分析报表一把梭。

下一节：**关联设计**——嵌入(embed) vs 引用(reference)。