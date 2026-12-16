# Day09 - 索引与性能 / 数据校验

> 本节目标：建立 **性能意识**（给高频查询字段建索引）与 **数据质量意识**
> （用校验器/唯一约束保证数据合法、不重复）。两者都让 MongoDB 又快又干净。

---

## 1. 索引：性能与约束

- **普通索引**：加快该字段的查询（避免全表扫描）。
- **唯一索引** `unique=True`：既加速又约束——该字段值不可重复。

```python
db.users.create_index("email", unique=True)   # email 不能重复
db.users.create_index("name")                 # name 加速
db.users.list_indexes()                       # 查看索引
db.users.drop_index("email")                  # 删索引
```

> 建表思路：**where 里常出现、order/sort 的字段**都值得建索引；业务唯一键
> （手机号、邮箱、订单号、用户名）用 unique 索引兜底，防止重复脏数据。

---

## 2. 数据校验：两种防线

1. **应用层校验器**（写入前在 Python 里校验必填/类型/范围/正则）。
2. **数据库层**：unique 唯一索引 + 真实 MongoDB 的 schema validation
   （`$jsonSchema`）在库层强制规则。

本模块用**应用层 validate + unique 索引**双保险演示同样的思想：

```python
def validate_user(doc):
    if not doc.get("name"):          return False, "name 必填"
    if doc.get("age") and not 0 < doc["age"] < 150: return False, "age 越界"
    if not EMAIL_RE.match(str(doc.get("email",""))): return False, "email 非法"
    return True, "ok"
```

校验失败就**拒绝写入**，把脏数据挡在数据库门外。

---

## 3. 分层防护总结

| 层 | 手段 | 作用 |
|----|------|------|
| 应用代码 | validate 校验 | 必填/类型/范围/格式 |
| 数据库 | unique 索引 | 字段值不重复（兜底） |
| 数据库 | $jsonSchema(真实版) | 库层强制 schema |

> 生产环境最稳是"应用层校验 + 库层约束"一起用，校验失败应**捕获异常并给友好提示**。

---

## 4. 本节练习

[09-index-validation.py](Code/09-index-validation.py) 演示：建普通/唯一索引、
用校验器拦截非法文档、用唯一索引拦截重复邮箱、索引查看/删除。

```bash
python "Day09 - 索引与性能校验/Code/09-index-validation.py"
```

---

## 5. 你要记住的三句话

1. 查询字段建索引提速，业务唯一键用 `unique` 索引防重。
2. 应用层校验器 + 库层唯一约束 = 双保险。
3. 校验失败要 `try/except` 捕获，给用户友好提示。

下一节：**实战整合 + 评估**——把前九讲拼成一个完整小应用。