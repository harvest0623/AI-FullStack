# MongoDB 模块 —— 从文档模型到聚合与建模

> 本模块用 **10 天**，从零到一掌握 MongoDB。MongoDB 是最流行的**文档型 NoSQL
> 数据库**：**JSON 式灵活建模、水平可扩展、聚合分析强大**，是现代 AI 项目
> （日志、用户画像、非结构化数据落地）的常见选择。

## 为什么学 MongoDB

- **灵活**：无需预定义表结构，文档可自由增删字段，天然贴合 JSON / 程序对象。
- **强大查询**：内建丰富操作符（比较、逻辑、正则），还有聚合管道做复杂分析。
- **AI 友好**：向量检索、语义缓存、AI 应用的数据存取都常见 MongoDB。
- **可扩展**：分片 + 副本集，横向扩容顺手。

## 环境说明

本机 **未安装 pymongo、也无本地 mongod 服务**（`mongod` 命令与 `pymongo` 均不存在）。
因此本模块与前面 AutoGen 模块一致，自建一个**零依赖的模拟 pymongo 层**
[framework_mock_pymongo.py](framework_mock_pymongo.py)（复制到每个 Day 的 Code/
目录保证独立可跑）。它用内存 `list[dict]` 存文档，**API 面与真实 pymongo 对齐**：

```python
from mock_pymongo import MongoClient
client = MongoClient()
db = client.mydb                 # 库
users = db.users                 # 集合
users.insert_one({"name": "小明", "age": 20})
doc = users.find_one({"name": "小明"})
```

> 这样你学会的语法/语义在装好真实 MongoDB + pymongo 后**无缝迁移**，只需把
> `from mock_pymongo import MongoClient` 换成 `from pymongo import MongoClient`
> 并接上真实连接串即可。

每个 Day 的目录结构：

```
DayXX - 主题/
  README.md       讲解与要点
  Code/
    mock_pymongo.py  共享模拟框架(复制自根目录)
    01-xxx.py     可直接运行的脚本(带断言验证)
    ...
```

## 10 天路线

| 天 | 主题 | 你会做出来 |
|----|------|-----------|
| 01 | 认识 MongoDB 与文档范式 | 库/集合/文档/Bson，内存库演示 |
| 02 | CRUD 入门 | insert_one/many、find、find_one |
| 03 | 查询过滤与投影 | 比较/逻辑/正则操作符、projection |
| 04 | 更新操作 | $set/$inc/$push/$pull/$unset |
| 05 | 删除与批量/计数 | delete_one/many、count_documents、sort/limit |
| 06 | _id/ObjectId 与索引 | 唯一索引、查询走索引、create_index |
| 07 | 聚合管道 | $match/$group/$sort/$project/$limit |
| 08 | 关联设计 | 嵌入 vs 引用、模拟 lookup 手工连表 |
| 09 | 索引与校验器 | 覆盖索引、数据校验、批量操作性能 |
| 10 | 实战整合 + 评估 | 拼成完整图书/借阅小应用并做查询血案分析 |

## 怎么开始

```bash
# 推荐从 Day01 逐个阅读, 再看对应脚本并运行
python "Day01 - 认识 MongoDB 与文档范式/Code/01-doc-model.py"
```

## 速查

```python
from mock_pymongo import MongoClient

client = MongoClient()
db = client.school
db.students.insert_one({"name": "小明", "age": 20, "scores": [88, 92]})

# 查询: 大于等于 20 岁, 只要 name/age 字段
docs = list(db.students.find(
    {"age": {"$gte": 20}},
    {"_id": 0, "name": 1, "age": 1},
))

# 更新: 年龄 +1, 并把一门成绩压入数组
db.students.update_one(
    {"name": "小明"},
    {"$inc": {"age": 1}, "$push": {"scores": 95}},
)

# 聚合: 按年龄分组, 统计每组人数与平均分
pipeline = [
    {"$match": {"age": {"$gte": 18}}},
    {"$group": {"_id": "$age", "人数": {"$sum": 1}}},
    {"$sort": {"人数": -1}},
]
for row in db.students.aggregate(pipeline):
    print(row)
```

真机部署后启动本地库：`mongod --dbpath ./data`，用 `mongosh`/`MongoClient` 连接 `mongodb://127.0.0.1:27017`。