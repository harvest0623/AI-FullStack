# Day02 - CRUD 入门

> 本节目标：掌握 MongoDB 最核心的四类操作 C-R-U-D，并对记住它们的 API 形态。

---

## 1. 四个核心操作一览

以 `db.shop.inventory` 集合为例：

| 操作 | 方法 | 说明 |
|------|------|------|
| **C** Create | `insert_one(doc)` / `insert_many([...])` | 插入一条 / 多条 |
| **R** Read | `find(query)` / `find_one(query)` | 返回游标 / 单条文档 |
| **U** Update | `update_one(query, update)` / `update_many` | 更新单条 / 多条 |
| **D** Delete | `delete_one(query)` / `delete_many(query)` | 删除单条 / 多条 |

> `{}` 空筛选 = 匹配集合里所有文档。

---

## 2. 关键概念：查询筛选器(query)

`find`/`update`/`delete` 第一个参数是**筛选器**，用的是"对字段做匹配"的形式：

```python
find({"name": "保温杯"})            # name == 保温杯
find({"stock": {"$lt": 40}})       # stock < 40
find({})                            # 全部
```

这个筛选语法贯穿所有操作，是 MongoDB 的灵魂。下一节我们会展开所有比较操作符。

---

## 3. 更新操作符简介

更新时用 `$` 操作符描述"怎么改"：

```python
{"$set": {"stock": 100}}        # 设置字段值
{"$inc": {"stock": -2}}         # 数值增减(可正可负)
{"$push": {"tags": "x"}}        # 往数组加一项
{"$unset": {"field": ""}}       # 删掉某个字段
```

> 注意：`update` 里必须用 `$` 操作符，否则框架/引擎会认为你要"整体替换整篇文档"。

---

## 4. 本节练习

[02-crud-basics.py](Code/02-crud-basics.py) 在"商品库存"集合上完成完整 CRUD：

- C: insert_one / insert_many
- R: find / find_one / sort 排序
- U: update_one / update_many + $set/$inc
- D: delete_one / delete_many

```bash
python "Day02 - CRUD 入门/Code/02-crud-basics.py"
```

---

## 5. 你要记住的三句话

1. CRUD = `insert` / `find` / `update` / `delete`，第一个参数都是筛选器。
2. `{}` 匹配全部；`{"字段": {"$操作": 值}}` 描述条件。
3. 更新用 `$` 操作符（`$set`/`$inc`/`$push`/...），不要整体覆盖。

下一节：深入**查询过滤与投影**，学会精确筛选和只取需要的字段。