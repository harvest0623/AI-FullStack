# Day04 - 更新操作 ($set/$inc/$push/$pull/$unset)

> 本节目标：掌握 MongoDB 更新文档的操作符。更新不同于"整体替换"，用 `$` 操作符
> 精准地修改文档的某部分字段或数组。

---

## 1. 常用更新操作符

| 操作符 | 作用 | 示例 |
|--------|------|------|
| `$set` | 设置 / 新增字段 | `{"$set": {"status": "published"}}` |
| `$inc` | 数值增减 | `{"$inc": {"likes": 1, "views": 30}}` |
| `$push` | 数组末尾压入一项 | `{"$push": {"tags": "nosql"}}` |
| `$pull` | 从数组移除匹配项 | `{"$pull": {"tags": "nosql"}}` |
| `$addToSet` | 数组去重压入(集合语义) | `{"$addToSet": {"tags": "x"}}` |
| `$unset` | 删除字段 | `{"$unset": {"likes": ""}}` |
| `$rename` | 字段重命名 | `{"$rename": {"old": "new"}}` |

> 可以一次给多个操作符组合：`{"$push": {"tags": "x"}, "$inc": {"views": 0}}`。

---

## 2. `$set` vs `$inc`

- `$set`：直接赋值为某值（覆盖）。
- `$inc`：在原有值上**增减**（可正可负），自动取原值再算。适合计数、库存、评分。

```python
{"$set": {"stock": 100}}   # 直接设 100
{"$inc": {"stock": -2}}    # 原值 - 2
```

---

## 3. 数组操作：`$push` / `$pull` / `$addToSet`

- `$push`：**无脑压入**，允许重复。
- `$addToSet`：**去重**，已存在就不加（像集合）。
- `$pull`：**移除**所有匹配的项（可传标量或条件）。

```python
{"$addToSet": {"tags": "python"}}   # 重复不了
{"$pull": {"tags": "nosql"}}        # 移除 nosql
```

---

## 4. update_one vs update_many

- `update_one`：只更新**第一条**命中的文档。
- `update_many`：更新**所有**命中文档，常用于全量操作。

```python
db.posts.update_many({}, {"$inc": {"views": 1}})   # 全站浏览量 +1
```

返回结果含 `matched_count`(命中) 和 `modified_count`(改动 实际值的) 。

---

## 5. 本节练习

[04-update-ops.py](Code/04-update-ops.py) 在"博客文章"集合上逐一演示上述操作符并断言。

```bash
python "Day04 - 更新操作/Code/04-update-ops.py"
```

---

## 6. 你要记住的三句话

1. 更新 = `update(query, {$操作符: {...}})`，`query` 找目标，`$操作符` 描述怎么改。
2. `$set`覆盖 / `$inc`增减 / `$unset`删除；数组用 `$push`/`$pull`/`$addToSet`。
3. `update_many` 批量改，看 `matched`/`modified` 判断效果。

下一节：**删除与批量/计数**——清空、统计、排序分页。