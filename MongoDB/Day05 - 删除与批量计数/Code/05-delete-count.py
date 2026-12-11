"""
Day05 练习：删除、批量、计数、排序分页
====================================
在"订单 orders"集合上演示:
  delete_one / delete_many       删除
  count_documents                计数
  find().sort().limit().skip()   排序 + 分页
  distinct / drop                去重 / 清空集合

运行:
  python "Day05 - 删除与批量计数/Code/05-delete-count.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    orders = MongoClient().shop.orders
    orders.delete_many({})
    orders.insert_many([
        {"no": "A001", "user": "小明", "amount": 80,  "status": "已支付"},
        {"no": "A002", "user": "小红", "amount": 150, "status": "待支付"},
        {"no": "A003", "user": "小明", "amount": 60,  "status": "已支付"},
        {"no": "A004", "user": "小刚", "amount": 220, "status": "已支付"},
        {"no": "A005", "user": "小红", "amount": 40,  "status": "已取消"},
    ])
    print("插入订单:", orders.count_documents({}), "笔\n")

    # ---------- 计数 count_documents ----------
    print("1) count_documents 计数")
    n = orders.count_documents({"status": "已支付"})
    assert n == 3
    print(f"   已支付订单 {n} 笔")

    # ---------- 排序 + 分页 ----------
    print("\n2) sort + skip + limit 分页")
    top2 = list(orders.find().sort("amount", -1).skip(0).limit(2))
    assert len(top2) == 2 and top2[0]["amount"] == 220
    print("   按金额降序, 第 1 页(2条):", [(o["no"], o["amount"]) for o in top2])
    page2 = list(orders.find().sort("amount", -1).skip(2).limit(2))
    assert len(page2) == 2 and page2[0]["amount"] == 80
    print("   第 2 页(2条):", [(o["no"], o["amount"]) for o in page2])

    # ---------- distinct ----------
    print("\n3) distinct 去重取值")
    users = orders.distinct("user")
    assert set(users) == {"小明", "小红", "小刚"}
    print("   下单用户:", users)

    # ---------- delete_one ----------
    print("\n4) delete_one 删除单条")
    res = orders.delete_one({"no": "A005"})
    assert res.deleted_count == 1
    print(f"   删除 A005(已取消), 剩余 {orders.count_documents({})} 笔")

    # ---------- delete_many ----------
    print("5) delete_many 批量删除")
    res = orders.delete_many({"amount": {"$lt": 100}})
    assert res.deleted_count == 2   # A001(80), A003(60)
    print(f"   删除金额<100 的 {res.deleted_count} 笔, 剩余 {orders.count_documents({})} 笔")
    assert orders.count_documents({}) == 2

    # ---------- drop 清空集合 ----------
    print("6) drop 清空集合")
    orders.drop()
    assert orders.count_documents({}) == 0
    print(f"   drop 后计数为 {orders.count_documents({})}, 集合已清空")

    print("\n删除/计数/分页/去重全部断言通过 ✓")


if __name__ == "__main__":
    main()