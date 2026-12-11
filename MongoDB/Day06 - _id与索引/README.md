# Day06 - _id/ObjectId 与索引

> 本节目标：理解主键 `_id` 与自动 ObjectId，以及**索引**的作用：查询加速 + 唯一约束。

---

## 1. `_id` 主键

- MongoDB 每条文档都有 `_id`，**全局唯一、天然不可重复**。
- 未指定时自动生成 **ObjectId**（12 字节：时间戳+机器+计数器，可排序）。
- 也可手动指定业务主键：`insert_one({"_id": "user-1001", ...})`。

通过 `_id` 精确读最快（走主键索引）：

```python
db.users.find_one({"_id": id1})
```

---

## 2. 索引 index

索引是"字段 → 文档位置"的有序结构，类似书的目录，作用有二：

1. **查询加速**：按索引字段查，无需全表扫描（B+ 树跳查）。
2. **唯一约束**：`unique=True` 保证字段值不重复（如 email、用户名、订单号）。

```python
db.users.create_index("email", unique=True)   # email 不允许重复
db.users.list_indexes()                        # 查看所有索引
```

> `_id` 自动就有唯一索引；其他字段要约束/加速需手动建索引。

---

## 3. 唯一索引实战

```python
users.create_index("email", unique=True)
users.insert_one({"email": "a@x.com"})
users.insert_one({"email": "a@x.com"})   # 重复 -> 抛错
```

被拦截后程序应捕获异常并给出友好提示（如"邮箱已被注册"）。

---

## 4. 本节练习

[06-id-index.py](Code/06-id-index.py) 演示：
自动 `_id` + 用 `_id` 查询、自定义 `_id`、查看索引、
建 `email` 唯一索引并验证重复插入被拦截。

```bash
python "Day06 - _id与索引/Code/06-id-index.py"
```

---

## 5. 你要记住的三句话

1. 每条文档自带唯一 `_id`（默认 ObjectId，也可自定义主键）。
2. 索引 = 查询加速 + `unique` 唯一约束。
3. 高频查询/需保证唯一的字段建索引，`create_index(field, unique=True)`。

下一节：MongoDB 的**聚合管道 aggregation**——做统计分析的利器。