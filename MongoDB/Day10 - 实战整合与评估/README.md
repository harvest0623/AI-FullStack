# Day10 - 实战整合与评估

> 最后一节：把前 9 讲的所有能力拼成一个完整的小应用——**图书借阅系统**，
> 并给出一份"能力评估/自检清单"检验整体掌握度。

---

## 1. 小应用：图书馆借阅系统

一起来观察数据怎么建模、流转：

```
books   图书    {title, category, borrow_count, tags}
readers 读者    {name, email}   email 唯一索引
borrows 借阅    {reader_id, book_id, due}   -> 看书借了哪本、何时还
```

- **嵌入**：读者信息不重复存，借阅记录通过 `reader_id/book_id` **引用**图书与读者。
- **索引**：`email` 唯一、`category`、`borrow_count` 加速查询/排序。
- **流程**：登记图书 → 登记读者 → 借书(写 borrows + 图书 borrow_count+1) →
  归还(删 borrows 记录)。

---

## 2. 用到的全部能力

| 天 | 能力 | 在本应用里的落地 |
|----|------|----------------|
| 1 | 文档范式/建模 | 每本书是一条自由 JSON 文档，含 tags 数组 |
| 2 | CRUD | insert_many 登记、find 查找、update 借阅+1、delete 归还 |
| 3 | 查询/投影 | `borrow_count: {$gt: 0}`、按字段 find |
| 4 | 更新操作符 | `$inc` 累加借阅量 |
| 5 | 删除/计数/分页 | delete 归还、count_documents 统计 |
| 6 | _id/索引 | email 唯一索引、_id 跨集合引用 |
| 7 | 聚合 | $group 按类别统计、$sort+$limit 最热图书 |
| 8 | 关联设计 | borrows 用 reader_id/book_id 引用两集合 |
| 9 | 校验/性能 | 唯一索引+业务规则 |

> 你会发现：**一个程序 = 建模 + 索引 + CRUD + 聚合** 四件事循环往复。

---

## 3. 真实 MongoDB 的迁移

本模块全程用 `mock_pymongo.py` 离线演示。真实部署只需两步：

1. 启动库：`mongod --dbpath ./data`（或用 Docker/云托管）。
2. 换连接：`from pymongo import MongoClient; client = MongoClient("mongodb://127.0.0.1:27017")`

其余 API（`db.col.find(...)` / `aggregate(...)` / `update_one`...）**完全一致**，
学到的知识无损迁移。

---

## 4. 本节练习

[10-library-app.py](Code/10-library-app.py) 完整跑一遍图书借阅系统的登记-借出-归还-
聚合分析，最后打印能力自检清单，并全部断言通过。

```bash
python "Day10 - 实战整合与评估/Code/10-library-app.py"
```

---

## 5. 评估清单（对着自检）

- [ ] 能建库→集合→文档，理解文档范式与字段自由
- [ ] 能写 CRUD：insert / find / update / delete
- [ ] 会用比较/逻辑/正则操作符 + projection 投影
- [ ] 会用 `$set/$inc/$push/$pull/$unset` 更新
- [ ] 会计数、排序、skip+limit 分页、distinct 去重
- [ ] 理解 `_id` 与唯一索引
- [ ] 会用聚合管道 `$match/$group/$sort/$limit/$project`
- [ ] 会用数据建模：嵌入 vs 引用
- [ ] 有"索引提速 + 校验防脏"的性能与质量意识
- [ ] 能独立整合出一个完整小应用

---

## 6. 下一站

MongoDB 是 AI 应用中**数据落地**的一站。接下来可以：

- 把 MongoDB 接入 **FastAPI**（前面模块）做真实数据接口；
- 用 MongoDB 存 **RAG** 的向量与上下文；
- 上生产前看副本集(高可用) / 分片(水平扩展)。

恭喜你完成 MongoDB 模块！