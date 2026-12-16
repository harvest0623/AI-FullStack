"""
MongoDB 板块共享模拟框架
=======================
零依赖重现 pymongo 的核心 API，供全板块各章脚本复用，内部用内存 list[dict] 存文档。

支持的 API 面（与真实 pymongo 对齐）：
  - MongoClient         客户端; db = client.<库>; col = db.<集合> (dotted 访问)
  - Collection 方法:
      insert_one / insert_many
      find(返回可链式 .sort/.limit/.distinct 的游标)
      find_one / find_one_and_update
      update_one / update_many
      delete_one / delete_many / count_documents
      aggregate(聚合管道) / create_index / distinct / drop
  - 过滤操作符:  $eq $gt $gte $lt $lte $ne $in $nin $exists $regex
                 逻辑: $and $or $not（数组形式）
  - 更新操作符:  $set $inc $push $pull $unset $pushall $addToSet

进入真实环境时, 只需把 import 换成 `from pymongo import MongoClient` 并接上连接串
(其余 API 调用形态完全一致)。

本文件被复制到每个 Day 的 Code/ 目录以保证各章独立可运行。
"""
from __future__ import annotations
import copy
import re
import itertools
import uuid


class ObjectId(str):
    """模拟 ObjectId: 一个可读的唯一字符串 id。"""
    _counter = itertools.count()

    def __new__(cls, val=None):
        if val is None:
            val = "".join(f"{next(cls._counter) + 1:012d}")
        return super().__new__(cls, str(val))


def _deepcopy(doc: dict) -> dict:
    return copy.deepcopy(doc)


def _path_get(doc: dict, path: str):
    """按点路径取值, 支持 a.b.c。"""
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _compare(op, field_val, expect):
    """单字段比较匹配。field_val 可能缺失(视为 None)。"""
    if op == "$eq":
        return field_val == expect
    if op == "$ne":
        return field_val != expect
    if op == "$gt":
        return field_val is not None and field_val > expect
    if op == "$gte":
        return field_val is not None and field_val >= expect
    if op == "$lt":
        return field_val is not None and field_val < expect
    if op == "$lte":
        return field_val is not None and field_val <= expect
    if op == "$in":
        return field_val in expect
    if op == "$nin":
        return field_val not in expect
    if op == "$exists":
        path = None  # caller 已知道；这里直接判断字段是否存在
        # 用特殊标记: 判断通过是否"存在"
        return True if (expect is True) == (field_val is not None) else False
    if op == "$regex":
        return field_val is not None and bool(re.search(expect, str(field_val)))
    raise ValueError(f"未知比较操作符: {op}")


def _matches(doc: dict, query: dict) -> bool:
    """判断一条文档是否命中查询条件。"""
    for field, cond in query.items():
        if field == "$and":
            if not all(_matches(doc, c) for c in cond):
                return False
            continue
        if field == "$or":
            if not any(_matches(doc, c) for c in cond):
                return False
            continue
        if field == "$not":
            # 取反
            if _matches(doc, cond):
                return False
            continue

        # 处理点路径的存在性: 用 has_field
        present = _has_path(doc, field)
        if isinstance(cond, dict) and set(cond).intersection(
                {"$exists", "$gt", "$gte", "$lt", "$lte", "$in", "$nin", "$ne",
                 "$eq", "$regex"}):
            if "$exists" in cond:
                if not _compare_over_exists(cond["$exists"], present):
                    return False
            else:
                val = _path_get(doc, field)
                ok = all(_compare(c[0], val, c[1]) for c in cond.items()
                         if len(c) >= 1)
                ok = True
                for op, exp in cond.items():
                    if op == "$exists":
                        continue
                    if op[0] == "$":
                        if not _compare(op, val, exp):
                            ok = False
                            break
                    else:
                        # 混合: 如 {"a": 1} 也算相等
                        if field in doc and doc[field] != exp:
                            ok = False
                            break
                        elif field not in doc:
                            ok = False
                            break
                if not ok:
                    return False
            continue

        # 普通字段匹配
        val = _path_get(doc, field)
        if isinstance(val, list):
            # 数组字段: 标量条件 = 数组包含该元素(元素可为 skalar 或匹配子文档)
            if isinstance(cond, dict):
                if not any(_matches({"$elt": x}, {"$elt": cond}) for x in val):
                    return False
            elif cond not in val:
                return False
            continue
        if isinstance(cond, dict):
            # 纯隐式相等, 少见; 这里按整体相等
            if present and val == cond:
                continue
            return False
        else:
            if present and val == cond:
                continue
            return False
    return True


def _flatten(doc: dict) -> dict:
    return doc  # 简化


def _has_path(doc: dict, path: str) -> bool:
    cur = doc
    parts = path.split(".")
    for i, p in enumerate(parts):
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return False
    return True


def _compare_over_exists(expect_bool, present: bool) -> bool:
    return present == expect_bool


class _Cursor:
    """find 返回的游标, 支持 sort/limit/distinct, 可迭代为文档。"""

    def __init__(self, col, query, projection=None):
        self._col = col
        self._query = query or {}
        self._projection = projection
        self._sort = None
        self._limit = None
        self._skip_n = 0

    def _documents(self):
        for doc in self._col._all_docs():
            if _matches(doc, self._query):
                yield _deepcopy(doc)

    def sort(self, *args):
        if len(args) == 1 and isinstance(args[0], list):
            self._sort = [(k, v) for k, v in args[0]]
        elif len(args) == 2:
            self._sort = [(args[0], args[1])]
        return self

    def skip(self, n: int):
        self._skip_n = n
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def distinct(self, key: str):
        out = []
        for doc in self._col._all_docs():
            if _matches(doc, self._query):
                v = _path_get(doc, key)
                if v is not None and v not in out:
                    out.append(v)
        return out

    def __iter__(self):
        docs = list(self._documents())
        if self._sort:
            for key, direction in reversed(self._sort):
                docs.sort(key=lambda d: (_path_get(d, key) is None,
                                         _path_get(d, key) or ""), reverse=(direction == -1))
        if self._skip_n:
            docs = docs[self._skip_n:]
        if self._limit is not None:
            docs = docs[: self._limit]
        for d in docs:
            yield _project(d, self._projection)

    def __len__(self):
        return sum(1 for _ in self._documents())


def _project(doc: dict, projection) -> dict:
    if not projection:
        return doc
    out = {}
    if "_id" in projection and projection["_id"] == 0:
        pass
    else:
        out["_id"] = doc.get("_id")
    include = {k: v for k, v in projection.items() if k != "_id" and v == 1}
    exclude = {k for k, v in projection.items() if k != "_id" and v == 0}
    if include:
        for k in include:
            v = _path_get(doc, k)
            if v is not None:
                out[k] = v
    elif exclude:
        for k, v in doc.items():
            if k not in exclude:
                out[k] = v
    return out


class _BulkResult:
    def __init__(self):
        self.deleted_count = 0
        self.upserted_count = 0


class _Collection:
    """内存中的 MongoDB 集合。"""

    def __init__(self, db, name: str):
        self._db = db
        self.name = name
        self._docs: list[dict] = []
        self._indexes = {"_id": {"unique": True}}

    def _all_docs(self):
        return self._docs

    # ---------- 插入 ----------
    def _check_unique(self, d: dict):
        """插入前校验唯一索引: 同字段值在现有文档中是否撞车。"""
        for name, meta in self._indexes.items():
            if not meta.get("unique"):
                continue
            key = None
            # 索引可能是单字段字符串或多字段列表
            if name == "_id":
                key = "_id"
            else:
                # name 形如 "email" 或 "a_b"
                if len(name.split("_")) == 1:
                    key = name
                else:
                    continue
            val = d.get(key)
            if val is None:
                continue
            for other in self._docs:
                if other.get(key) == val:
                    raise ValueError(f"唯一索引 {key} 冲突: '{val}' 已存在")

    def insert_one(self, doc: dict):
        d = _deepcopy(doc)
        d.setdefault("_id", ObjectId())
        self._check_unique(d)
        for idx in self._docs:
            if idx["_id"] == d["_id"]:
                raise ValueError(f"主键 _id 冲突: {d['_id']}")
        self._docs.append(d)
        return _InsertOneResult(self, d["_id"])

    def insert_many(self, docs: list, ordered=True):
        ids = []
        for doc in docs:
            res = self.insert_one(doc)
            ids.append(res.inserted_id)
        return _InsertManyResult(ids)

    # ---------- 查询 ----------
    def find(self, query=None, projection=None):
        return _Cursor(self, query, projection)

    def find_one(self, query=None, projection=None):
        cur = _Cursor(self, query, projection)
        docs = list(cur)
        return docs[0] if docs else None

    def count_documents(self, query=None):
        return sum(1 for d in self._docs if _matches(d, query or {}))

    def distinct(self, key: str):
        return _Cursor(self, {}).distinct(key)

    # ---------- 更新 ----------
    def update_many(self, query, update):
        matched = 0
        modified = 0
        for doc in self._docs:
            if _matches(doc, query):
                matched += 1
                if _apply_update(doc, update):
                    modified += 1
        return _UpdateResult(matched, modified)

    def update_one(self, query, update):
        for doc in self._docs:
            if _matches(doc, query):
                matched = 1
                modified = 1 if _apply_update(doc, update) else 0
                return _UpdateResult(matched, modified)
        return _UpdateResult(0, 0)

    def find_one_and_update(self, query, update, return_document=True):
        for doc in self._docs:
            if _matches(doc, query):
                _apply_update(doc, update)
                return _deepcopy(doc)
        return None

    # ---------- 删除 ----------
    def delete_one(self, query):
        for i, doc in enumerate(self._docs):
            if _matches(doc, query):
                del self._docs[i]
                return _DeleteResult(1)
        return _DeleteResult(0)

    def delete_many(self, query):
        kept = [d for d in self._docs if not _matches(d, query)]
        deleted = len(self._docs) - len(kept)
        self._docs = kept
        return _DeleteResult(deleted)

    # ---------- 聚合 ----------
    def aggregate(self, pipeline: list):
        docs = [_deepcopy(d) for d in self._docs]
        for stage in pipeline:
            docs = _apply_stage(docs, stage)
        return docs

    # ---------- 索引 ----------
    def create_index(self, keys, unique=False):
        """keys: [("age", 1)] 或 "age"。 保存用于去重/存在检查。"""
        if isinstance(keys, str):
            keys = [(keys, 1)]
        name = "_".join(k[0] for k in keys)
        self._indexes[name] = {"unique": unique}
        # 若唯一索引: 检查当前数据无重复
        if unique and keys:
            key = keys[0][0]
            vals = [d.get(key) for d in self._docs]
            if len(vals) != len(set(str(v) for v in vals)):
                raise ValueError(f"唯一索引 {key} 已存在重复值")
        return name

    def list_indexes(self):
        return [{"name": k, "unique": v["unique"]} for k, v in self._indexes.items()]

    def drop_index(self, name: str):
        self._indexes.pop(name, None)

    def drop(self):
        self._docs = []
        self._indexes = {"_id": {"unique": True}}

    def __repr__(self):
        return f"<Collection {self._db.name}.{self.name} ({len(self._docs)} docs)>"


class _InsertOneResult:
    def __init__(self, col, inserted_id):
        self.inserted_id = inserted_id


class _InsertManyResult:
    def __init__(self, ids):
        self.inserted_ids = ids


class _UpdateResult:
    def __init__(self, matched_count, modified_count):
        self.matched_count = matched_count
        self.modified_count = modified_count


class _DeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class _Database:
    """模拟数据库: db.<集合名> 取到集合。"""

    def __init__(self, client, name: str):
        self._client = client
        self.name = name
        self._collections = {}

    def __getattr__(self, item):
        if item.startswith("_"):
            raise AttributeError(item)
        if item not in self._collections:
            self._collections[item] = _Collection(self, item)
        return self._collections[item]

    def collection_names(self):
        return list(self._collections)

    def list_collection_names(self):
        return list(self._collections)

    def drop_collection(self, name):
        if name in self._collections:
            del self._collections[name]

    def __repr__(self):
        return f"<Database {self.name}>"


class MongoClient:
    """模拟客户端。 db = client.<库名> 访问库。"""

    def __init__(self, host="localhost", port=27017, connect=True):
        self.host = host
        self.port = port
        self._dbs = {}

    def __getattr__(self, item):
        if item.startswith("_"):
            raise AttributeError(item)
        return self.__getitem__(item)

    def __getitem__(self, name):
        if name not in self._dbs:
            self._dbs[name] = _Database(self, name)
        return self._dbs[name]

    def db_names(self):
        return list(self._dbs)

    def list_database_names(self):
        return list(self._dbs)

    def drop_database(self, name):
        self._dbs.pop(name, None)

    def close(self):
        pass

    def __repr__(self):
        return f"<MongoClient 内存模拟 mongodb://{self.host}:{self.port}>"


# ---------- 更新操作符实现 ----------
def _apply_update(doc: dict, update: dict) -> bool:
    """按 pymongo 风格应用更新。返回是否实际修改。"""
    modified = False
    # 若以 $ 开头为"更新操作符"; 否则为整体替换(replace)
    if all(k.startswith("$") for k in update):
        for op, spec in update.items():
            modified = _apply_op(doc, op, spec) or modified
    else:
        # replace 整篇文档
        new_doc = _deepcopy(dict(update))
        if "_id" in doc:
            new_doc["_id"] = doc["_id"]
        doc.clear()
        doc.update(new_doc)
        modified = True
    return modified


def _set_path_obj(doc: dict, path: str, value):
    parts = path.split(".")
    cur = doc
    for i, p in enumerate(parts[:-1]):
        if isinstance(cur.get(p), dict):
            cur = cur[p]
        else:
            cur[p] = {}
            cur = cur[p]
    cur[parts[-1]] = value


def _get_path_obj(doc: dict, path: str):
    cur = doc
    for p in path.split("."):
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return None
    return cur is not None


def _apply_op(doc: dict, op: str, spec: dict) -> bool:
    modified = False
    if op == "$set":
        for k, v in spec.items():
            _set_path_obj(doc, k, _deepcopy(v))
            modified = True
    elif op == "$unset":
        for k in spec:
            parts = k.split(".")
            cur = doc
            for p in parts[:-1]:
                cur = cur.get(p, {}) if isinstance(cur, dict) else {}
            if isinstance(cur, dict) and parts[-1] in cur:
                del cur[parts[-1]]
                modified = True
    elif op == "$inc":
        for k, v in spec.items():
            old = _path_get(doc, k) or 0
            _set_path_obj(doc, k, old + v)
            modified = True
    elif op == "$push":
        for k, v in spec.items():
            arr = _path_get(doc, k)
            if arr is None:
                _set_path_obj(doc, k, [])
                arr = _path_get(doc, k)
            arr.append(_deepcopy(v))
            modified = True
    elif op == "$pushAll":
        for k, v in spec.items():
            arr = _path_get(doc, k) or []
            if arr is None:
                arr = []
            arr.extend(_deepcopy(v))
            _set_path_obj(doc, k, arr)
            modified = True
    elif op == "$pull":
        for k, v in spec.items():
            arr = _path_get(doc, k)
            if isinstance(arr, list):
                if isinstance(v, dict):
                    arr[:] = [x for x in arr if not _matches({"x": x}, {"x": v})]
                else:
                    arr[:] = [x for x in arr if x != v]
                modified = True
    elif op == "$addToSet":
        for k, v in spec.items():
            arr = _path_get(doc, k)
            if arr is None:
                _set_path_obj(doc, k, [])
                arr = _path_get(doc, k)
            if v not in arr:
                arr.append(_deepcopy(v))
                modified = True
    else:
        raise ValueError(f"未实现更新操作符: {op}")
    return modified


# ---------- 聚合阶段实现(简化但常用够用) ----------

def _expr_value(doc: dict, expr):
    """解析聚合表达式: $字段 取字段值; 非 $ 当常量; {运算} 递归。"""
    if isinstance(expr, dict):
        if "$concat" in expr:
            return "".join(str(_expr_value(doc, x)) for x in expr["$concat"])
        if "$multiply" in expr:
            r = 1
            for x in expr["$multiply"]:
                r *= _expr_value(doc, x) or 0
            return r
    if isinstance(expr, str) and expr.startswith("$"):
        return _path_get(doc, expr[1:])
    return expr


def _group_spec_src(acc_spec):
    """从累加器 spec 取"被累加的表达式/字段"。如 {"$sum": "$point"} -> "$point"。"""
    if isinstance(acc_spec, dict):
        for op in ("$sum", "$avg", "$min", "$max"):
            if op in acc_spec:
                return acc_spec[op]
    return acc_spec


def _apply_stage(docs: list, stage: dict) -> list:
    if "$match" in stage:
        return [d for d in docs if _matches(d, stage["$match"])]

    if "$project" in stage:
        proj = stage["$project"]
        include = {}     # 字段名 -> 表达式(可为字符串$字段 / v==1 / 计算)
        for k, v in proj.items():
            if k == "_id":
                continue
            if v == 1 or v is True:
                include[k] = "SELF"
            else:
                include[k] = v     # $字段 或 {运算}
        keep_id = proj.get("_id", 1) not in (0, False)
        out = []
        for d in docs:
            nd = {}
            if keep_id and "_id" in d:
                nd["_id"] = d["_id"]
            if include:
                for fname, spec in include.items():
                    if spec == "SELF":
                        val = _path_get(d, fname)
                        if val is not None:
                            nd[fname] = _deepcopy(val)
                    else:
                        nd[fname] = _expr_value(d, spec)
            out.append(nd)
        return out

    if "$group" in stage:
        g = stage["$group"]
        groups = {}               # (可哈希key) -> dict

        def hashed(k):
            return k if isinstance(k, (str, int, float, bool, type(None))) else repr(k)

        for d in docs:
            key = _expr_value(d, g["_id"]) if g["_id"] is not None else None
            hk = hashed(key)
            if hk not in groups:
                groups[hk] = {"key": key, "acc": {}}
            gi = groups[hk]
            for fname, acc in g.items():
                if fname == "_id":
                    continue
                src = _group_spec_src(acc)
                val = _expr_value(d, src)
                op = list(acc)[0] if isinstance(acc, dict) else "$sum"
                if fname not in gi["acc"]:
                    if op == "$sum":
                        gi["acc"][fname] = 0
                    elif op in ("$min", "$max"):
                        gi["acc"][fname] = None
                    elif op == "$avg":
                        gi["acc"][fname] = []
                if op == "$sum":
                    gi["acc"][fname] += (val or 0)
                elif op == "$min":
                    gi["acc"][fname] = val if gi["acc"][fname] is None else (val if val < gi["acc"][fname] else gi["acc"][fname])
                elif op == "$max":
                    gi["acc"][fname] = val if gi["acc"][fname] is None else (val if val > gi["acc"][fname] else gi["acc"][fname])
                elif op == "$avg":
                    gi["acc"][fname].append(val)

        out = []
        for gi in groups.values():
            row = {"_id": gi["key"]}
            for fname, v in gi["acc"].items():
                row[fname] = v if not _is_avg(g[fname]) else (sum(x or 0 for x in v) / len([x for x in v if x is not None]) if v else 0)
            out.append(row)
        return out

    if "$sort" in stage:
        items = list(stage["$sort"].items())
        # 多重排序: 后写的键优先级低, 从后到前做稳定排序
        for key, direction in reversed(items):
            def sort_key(d, k=key):
                v = _path_get(d, k)
                return (v is None, v if v is not None else "")
            docs = sorted(docs, key=sort_key, reverse=(direction == -1))
        return docs

    if "$limit" in stage:
        return docs[: stage["$limit"]]

    if "$skip" in stage:
        return docs[stage["$skip"]:]

    if "$unwind" in stage:
        path = stage["$unwind"] if isinstance(stage["$unwind"], str) else stage["$unwind"].get("path", "")
        path = path.lstrip("$")
        out = []
        for d in docs:
            arr = _path_get(d, path) or []
            for item in arr:
                nd = _deepcopy(d)
                _set_path_obj(nd, path, item)
                out.append(nd)
        return out

    return docs


def _is_avg(acc_spec: dict) -> bool:
    return isinstance(acc_spec, dict) and "$avg" in acc_spec


if __name__ == "__main__":
    # 框架自测
    client = MongoClient()
    col = client.test.tasks
    col.insert_many([
        {"name": "任务A", "status": "done", "point": 3, "team": "t1"},
        {"name": "任务B", "status": "todo", "point": 5, "team": "t1"},
        {"name": "任务C", "status": "todo", "point": 2, "team": "t2"},
        {"name": "任务D", "status": "done", "point": 8, "team": "t2"},
    ])
    assert client.test.tasks.count_documents({"status": "todo"}) == 2
    assert list(col.find({"point": {"$gte": 3}}, {"_id": 0, "name": 1}))[0]["name"] == "任务A"
    # 逻辑 $or
    assert col.count_documents({"$or": [{"status": "todo"}, {"point": 8}]}) == 3
    # 正则
    assert col.count_documents({"name": {"$regex": "任务[AC]"}}) == 2
    col.update_one({"name": "任务B"}, {"$inc": {"point": 1}})
    assert col.find_one({"name": "任务B"})["point"] == 6
    # $push
    col.update_one({"name": "任务A"}, {"$push": {"tags": "urgent"}})
    assert col.find_one({"name": "任务A"})["tags"] == ["urgent"]
    col.delete_many({"status": "todo"})
    assert col.count_documents({}) == 2
    # 聚合: 按 team 分组求和
    grp = col.aggregate([{"$group": {"_id": "$team", "total": {"$sum": "$point"}}}])
    totals = {r["_id"]: r["total"] for r in grp}
    assert totals["t1"] == 3 and totals["t2"] == 8, totals
    # 聚合: match->group->sort->limit
    col.insert_many([{"name": "e", "team": "t1", "point": 10},
                     {"name": "f", "team": "t2", "point": 1}])
    pipe = [{"$match": {"point": {"$gte": 2}}},
            {"$group": {"_id": None, "total": {"$sum": "$point"}, "avg": {"$avg": "$point"}}}]
    r = col.aggregate(pipe)[0]
    assert r["total"] == 21, r
    assert r["avg"] == 7.0, r
    # 排序
    sorted_docs = col.aggregate([{"$match": {}}, {"$sort": {"point": -1}}])
    assert sorted_docs[0]["point"] == 10
    # project 计算
    pp = col.aggregate([{"$project": {"name": 1, "point2": {"$multiply": ["$point", 2]}}}])
    first = pp[0]
    assert "point2" in first
    print("mock_pymongo 框架自测通过 ✓")