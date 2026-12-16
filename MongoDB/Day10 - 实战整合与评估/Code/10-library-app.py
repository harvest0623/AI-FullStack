"""
Day10 实战整合 + 评估
====================
拼一个完整小应用: 小型"图书借阅 library"系统, 把前面所有能力串起来一次:
  - 集合建模(读取记录)  + 嵌入借阅历史
  - 索引(email 唯一 / 借阅量排序查询)
  - CRUD 完整流程(登记->借出->归还->删除)
  - 聚合统计(按类别统计、最热图书、到期未还清单)
最后给出"评估/自检"清单, 核对理解了哪些能力。

运行:
  python "Day10 - 实战整合与评估/Code/10-library-app.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    client = MongoClient()
    db = client.library
    db.books.drop(); db.readers.drop(); db.borrows.drop()

    # ---------- 建模 & 索引 ----------
    books = db.books
    readers = db.readers
    borrows = db.borrows
    readers.create_index("email", unique=True)          # 读者邮箱唯一
    books.create_index("category")                       # 分类加速
    books.create_index("borrow_count")                   # 借阅量排序加速

    # ---------- 1. 登记图书(嵌入标签) ----------
    print("1) 登记图书")
    books.insert_many([
        {"title": "MongoDB 实战", "category": "数据库", "borrow_count": 0, "tags": ["nosql"]},
        {"title": "Redis 入门",   "category": "数据库", "borrow_count": 0, "tags": ["缓存"]},
        {"title": "AI 时代",      "category": "AI",     "borrow_count": 0, "tags": ["大模型"]},
        {"title": "数据结构",     "category": "算法",   "borrow_count": 0, "tags": ["算法"]},
    ])
    assert books.count_documents({}) == 4

    # ---------- 2. 登记读者 ----------
    print("\n2) 登记读者(邮箱唯一)")
    r1 = readers.insert_one({"name": "小明", "email": "xm@lib.com"}).inserted_id
    r2 = readers.insert_one({"name": "小红", "email": "xh@lib.com"}).inserted_id
    print("   读者 _id:", r1, r2)

    # ---------- 3. 借书(写到 borrows + 累加借阅量) ----------
    print("\n3) 借书: 写借阅记录 + 图书借阅量+1")
    b_mongo = books.find_one({"title": "MongoDB 实战"})["_id"]
    borrows.insert_one({"reader_id": r1, "book_id": b_mongo, "due": "2026-10-01"})
    books.update_one({"_id": b_mongo}, {"$inc": {"borrow_count": 1}})
    assert books.find_one({"title": "MongoDB 实战"})["borrow_count"] == 1

    b_ai = books.find_one({"title": "AI 时代"})["_id"]
    borrows.insert_many([
        {"reader_id": r1, "book_id": b_ai, "due": "2026-10-01"},
        {"reader_id": r2, "book_id": b_ai, "due": "2026-09-25"},
    ])
    books.update_one({"_id": b_ai}, {"$inc": {"borrow_count": 2}})
    print("   已产生 3 条借阅记录")

    # ---------- 4. 归还(删除借阅记录) ----------
    print("\n4) 归还: 删除对应借阅记录")
    borrows.delete_one({"reader_id": r1, "book_id": b_mongo})
    assert borrows.count_documents({"book_id": b_mongo}) == 0
    print("   小明已归还《MongoDB 实战》, 借阅记录数为 2")

    # ---------- 5. 聚合分析 ----------
    print("\n5) 聚合分析")
    print("   - 按类别统计图书数:")
    for row in books.aggregate([{"$group": {"_id": "$category", "本书": {"$sum": 1}}}]):
        print("     ", row)

    print("   - 最热门图书(借阅量最高):")
    hot = books.aggregate([{"$sort": {"borrow_count": -1}}, {"$limit": 1}])[0]
    print("     ", hot["title"], "被借", hot["borrow_count"], "次")
    assert hot["title"] == "AI 时代" and hot["borrow_count"] == 2

    print("   - 借阅量超过 0 的图书:")
    active = books.count_documents({"borrow_count": {"$gt": 0}})
    print("     ->", active, "本被借过")
    assert active == 2

    # ---------- 6. 评估自检清单 ----------
    print("\n" + "=" * 56)
    print("6) 本模块能力评估与自检")
    checklist = [
        ("文档范式/三层结构", "会建库-集合-文档, 理解字段自由/嵌套"),
        ("CRUD", "insert/find/update/delete 全套会用"),
        ("查询与投影", "$gt/$in/$regex/$or + projection 筛选"),
        ("更新操作符", "$set/$inc/$push/$pull/$unset"),
        ("删除/计数/分页", "delete_many/count/sort+skip+limit"),
        ("_id与索引", "主键+唯一索引约束"),
        ("聚合管道", "$match/$group/$sort/$limit/$project"),
        ("关联设计", "嵌入 vs 引用 + 模拟 lookup"),
        ("索引与校验", "唯一约束+应用层校验双保险"),
        ("实战整合", "把以上拼成本小应用 "),
    ]
    for name, desc in checklist:
        print(f"   [✓] {name}: {desc}")

    print("\n实战整合与评估全部断言通过 => MongoDB 模块通关! 🎉")


if __name__ == "__main__":
    main()