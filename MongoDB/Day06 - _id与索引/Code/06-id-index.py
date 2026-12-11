"""
Day06 练习：_id/ObjectId 与索引
==============================
掌握:
  - 每条文档自动 _id 主键(ObjectId 风格), 也可自定义
  - _id 天然唯一, 重复插入会撞主键(框架用唯一索引概念演示)
  - create_index 建索引(唯一索引 unique), list_indexes 查看
  - 用"唯一索引"约束字段不重复(如 email)
通过查找 _id 直接读取文档。

运行:
  python "Day06 - _id与索引/Code/06-id-index.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    users = MongoClient().app.users
    users.drop()

    # ---------- 1. 自动 _id ----------
    print("1) 自动生成 _id(ObjectId 风格唯一值)")
    r = users.insert_many([
        {"username": "alice", "email": "alice@x.com"},
        {"username": "bob",   "email": "bob@x.com"},
    ])
    ids = r.inserted_ids
    print(f"   插入 2 条, 生成的 _id: {ids}")
    assert len(set(ids)) == 2   # 唯一
    # 通过 _id 直接查
    one = users.find_one({"_id": ids[0]})
    assert one["username"] == "alice"
    print(f"   find_one(_id={ids[0]}) -> {one['username']}")

    # ---------- 2. 自定义 _id ----------
    print("\n2) 自定义 _id(用业务主键)")
    users.insert_one({"_id": "user-1001", "username": "carol"})
    c = users.find_one({"_id": "user-1001"})
    assert c["username"] == "carol"
    print("   自定义 _id='user-1001' 插入成功:", c)

    # ---------- 3. 索引: 查看 _id 索引 ----------
    print("\n3) list_indexes 查看索引")
    for idx in users.list_indexes():
        print(f"   - {idx['name']}  unique={idx['unique']}")
    assert any(i["name"] == "_id" for i in users.list_indexes())

    # ---------- 4. 建唯一索引约束 email ----------
    print("\n4) create_index 建唯一索引(email 不重复)")
    name = users.create_index("email", unique=True)
    print(f"   已建唯一索引: '{name}'")
    try:
        users.insert_one({"username": "eve", "email": "alice@x.com"})  # 撞车
        print("   竟然插入成功(不合理)")
        raise SystemExit("唯一索引未生效")
    except ValueError as e:
        print("   重复 email 被唯一索引拦截:", e)

    # ---------- 5. 索引意义 ----------
    print("\n5) 索引的意义")
    print("   真实 MongoDB 中, 带索引的字段查询走 B+ 树, 无需全表扫描;")
    print("   唯一索引还提供'字段值唯一'的数据约束。")

    # 再验证插入一个不重复 email 正常
    users.insert_one({"username": "eve", "email": "eve@x.com"})
    assert users.count_documents({"email": "eve@x.com"}) == 1
    print("   新的不重复 email 可正常插入 ✓")

    print("\n_id/ObjectId 与索引全部断言通过 ✓")


if __name__ == "__main__":
    main()