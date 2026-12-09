# Day01 - 认识 MongoDB 与文档范式

> 本节目标：理解 MongoDB 是**文档型(NoSQL)**数据库，掌握 库/集合/文档 三层结构与
> 文档范式（JSON 式、字段自由、天然支持嵌套与数组）。

---

## 1. MongoDB 是什么

MongoDB 是当下最流行的**文档数据库**。数据不是存在"表 + 行 + 列"，而是存在
**集合(Collection)** 中的 **文档(Document)**——一条文档就是一个 JSON 风格的对象：

```json
{ "name": "小明", "age": 20, "scores": [88, 92, 95] }
```

三层结构：

| MongoDB | 类比 SQL(MySQL) | 说明 |
|---------|----------------|------|
| 库 Database | 库 Database | `db = client.school` |
| 集合 Collection | 表 Table | `students = db.students` |
| 文档 Document | 行 Row | `{"name": "小明", ...}` |

---

## 2. 文档范式核心要点

- **字段自由**：每条文档不必有相同字段。小明有 `scores`，小红可以没有，小刚多一个 `address`。
- **天然嵌套**：字段可以是对象 `{"address": {"city": "北京"}}` 或数组 `[88, 92, 95]`。
- **BSON 类型**：内部用二进制 JSON(BSON)，支持字符串/数值/布尔/日期/数组/对象/OID 等。
- **_id 主键**：插入时自动生成全局唯一的 `_id`（ObjectId 风格）。

> 记忆口诀：**文档 = 一行能"装下整棵树"的 JSON**。复杂结构不用 JOIN，直接嵌进去，
> 取出来就是一个完整对象，极其贴合程序语言里的对象和 AI 应用里的 JSON。

---

## 3. MongoDB vs 关系型(MySQL)

| 维度 | MySQL | MongoDB |
|------|-------|---------|
| 结构 | 表、固定列、强 schema | 集合、文档、字段自由 |
| 关系 | 主外键 + JOIN | 嵌入(embed) 或 引用(reference) |
| 变更 | ALTER TABLE 麻烦 | 直接改文档即可 |
| 事务/一致性 | 强 ACID | 偏灵活(新版支持事务但更常用于流水型数据) |
| 最适合 | 强规则、银行/账务 | 日志、画像、非结构化、AI 场景 |

---

## 4. 本节练习

[01-doc-model.py](Code/01-doc-model.py) 复用 [mock_pymongo.py](Code/mock_pymongo.py)：

- 演示 库→集合→文档 三层访问
- 插入三条**字段不一致**的文档，验证"无固定表头"
- 读取并访问嵌套对象与数组字段

```bash
python "Day01 - 认识 MongoDB 与文档范式/Code/01-doc-model.py"
```

---

## 5. 你要记住的三句话

1. MongoDB 存的是**文档(JSON式)**，结构自由、天然嵌套。
2. 三层：**库 → 集合 → 文档**，类比 库 → 表 → 行。
3. 复杂结构用**嵌入**而非 JOIN，取一次就是一个完整对象。

下一节：正式进入**增删改查 CRUD** 入门。