# Day05 - 删除与批量/计数/分页

> 本节目标：掌握删除(`delete_one`/`delete_many`)、计数(`count_documents`)、
> 排序分页(`sort`/`skip`/`limit`) 与去重(`distinct`) 等常用批量操作。

---

## 1. 删除操作

| 方法 | 作用 |
|------|------|
| `delete_one(query)` | 删除**第一条**命中文档 |
| `delete_many(query)` | 删除**所有**命中文档 |

返回 `deleted_count` 表示真正删了几条。

```python
orders.delete_one({"no": "A005"})
orders.delete_many({"amount": {"$lt": 100}})
orders.drop()            # 清空整个集合
```

> 提醒：`delete_many({})` 会删光全部数据，务必确认筛选器无误。

---

## 2. 计数 `count_documents`

```python
orders.count_documents({"status": "已支付"})   # 满足条件的条数
orders.count_documents({})                     # 集合总条数
```

常用于校验写入是否成功、统计报表。

---

## 3. 排序 & 分页 `sort` / `skip` / `limit`

游标可链式调用：

```python
orders.find()
    .sort("amount", -1)   # -1 降序, 1 升序
    .skip(2)              # 跳过前 2 条
    .limit(2)             # 取 2 条
```

经典分页公式：`page = skip(页码*每页) + limit(每页)`。

---

## 4. 去重 `distinct` / 清空 `drop`

```python
orders.distinct("user")     # 返回字段去重后的所有值
orders.drop()               # 删除整个集合(含全部数据)
```

---

## 5. 本节练习

[05-delete-count.py](Code/05-delete-count.py) 在"订单"集合上演示：计数、排序分页、
distinct 去重、delete_one/delete_many、drop 清空。

```bash
python "Day05 - 删除与批量计数/Code/05-delete-count.py"
```

---

## 6. 你要记住的三句话

1. 删除用 `delete_one` / `delete_many`，看 `deleted_count`；`drop` 直接清空集合。
2. 计数 `count_documents`，统计报表必备。
3. 排序 + `skip`/`limit` = 分页；`distinct` = 去重取值。

下一节：深入 `_id`/ObjectId 与**索引**，理解唯一约束与查询加速。