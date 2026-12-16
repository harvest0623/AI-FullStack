"""
Day09 练习：索引与性能 / 数据校验
===============================
主题一 性能: 高频查询字段建索引(查询加速), 唯一索引(数据约束)
主题二 校验: 用应用层"校验器"在写入前校验必填/类型/取值范围
          (真实 MongoDB 可用 schema validation / $jsonSchema; 这里演示应用层思路)
演示: 造一批数据 -> 建唯一索引防止重复 -> 校验器拒绝非法文档 -> 统计校验命中。

运行:
  python "Day09 - 索引与性能校验/Code/09-index-validation.py"
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


EMAIL_RE = re.compile(r"^[\w.-]+@[\w.-]+\.\w+$")


def validate_user(doc: dict):
    """应用层校验器: 返回 (ok, 错误信息)。"""
    if not isinstance(doc.get("name"), str) or not doc["name"].strip():
        return False, "name 必填且为字符串"
    if "age" in doc and (not isinstance(doc["age"], int) or not (0 < doc["age"] < 150)):
        return False, "age 需是 1-149 的整数"
    if "email" in doc and not EMAIL_RE.match(str(doc["email"])):
        return False, "email 格式不合法"
    return True, "ok"


def insert_validated(col, doc):
    ok, msg = validate_user(doc)
    if not ok:
        raise ValueError(f"校验失败: {msg}")


def main() -> None:
    users = MongoClient().app.users
    users.drop()

    # ---------- 1. 建唯一索引(email) + 普通索引(name) ----------
    print("1) 建索引: email 唯一, name 普通(加速查询)")
    users.create_index("email", unique=True)
    users.create_index("name")
    print("   当前索引:")
    for idx in users.list_indexes():
        print(f"     - {idx['name']}  unique={idx['unique']}")

    # ---------- 2. 造一批数据 ----------
    print("\n2) 造 5 条用户(用校验器 + 捕获非法)")
    sample = [
        {"name": "alice", "age": 25, "email": "alice@x.com"},
        {"name": "bob",   "age": 30, "email": "bob@x.com"},
        {"name": "carol", "age": 40, "email": "carol@x.com"},
        {"name": "dave",  "age": 22, "email": "dave@x.com"},
        {"name": "eve",   "age": 35, "email": "eve@x.com"},
    ]
    for u in sample:
        insert_validated(users, u)
        users.insert_one(u)
    assert users.count_documents({}) == 5

    # ---------- 3. 校验器拒绝非法数据 ----------
    print("\n3) 校验器拦截非法数据:")
    bad_cases = [
        {"age": 28, "email": "bad@x.com"},                     # 缺 name
        {"name": "x", "age": 999, "email": "x@x.com"},         # age 越界
        {"name": "y", "email": "not-an-email"},                # email 非法
    ]
    for bad in bad_cases:
        try:
            insert_validated(users, bad)
            print("   (校验器实例被禁止, 不应执行到插入)")
        except ValueError as e:
            print("   - 拒绝:", bad, "=>", e)
    # 非法数据一个都不该进库
    assert users.count_documents({}) == 5

    # ---------- 4. 唯一索引兜底防重复 ----------
    print("\n4) 唯一索引兜底: 重复 email 直接写库会被拦截")
    users.drop_index("email")  # 先演示无索引时可能放过
    users.create_index("email", unique=True)
    try:
        users.insert_one({"name": "eve-dup", "email": "eve@x.com"})
        print("   (唯一索引实例应拦截)")
    except ValueError as e:
        print("   - 重复 email 被唯一索引拦截:", e)
    assert users.count_documents({"email": "eve@x.com"}) == 1

    # ---------- 5. 索引价值小结 ----------
    print("\n5) 小结")
    print("   查询用的字段建索引=>避免全表扫描; 需要唯一的字段建 unique 索引;")
    print("   应用层再配校验器, 双保险让库既快又干净。")

    print("\n索引与校验全部断言通过 ✓")


if __name__ == "__main__":
    main()