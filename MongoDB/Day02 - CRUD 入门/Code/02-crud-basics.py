"""
Day02 练习：CRUD 入门 (增查改删)
=============================
用最基础的四个操作搭建记忆:
  Create : insert_one / insert_many
  Read   : find(返回游标,可迭代) / find_one
  Update : update_one / update_many
  Delete : delete_one / delete_many
在"商品 inventory"集合上把这些操作都做一遍, 并断言验证。

运行:
  python "Day02 - CRUD 入门/Code/02-crud-basics.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    client = MongoClient()
    db = client.shop
    inventory = db.inventory

    # ---------- C: 新增 ----------
    print("=" * 56)
    print("C 新增 insert_one / insert_many")
    r1 = inventory.insert_one({"name": "咖啡杯", "price": 29, "stock": 50})
    print(f"  单条插入, 生成的 _id = {r1.inserted_id}")

    r2 = inventory.insert_many([
        {"name": "马克杯", "price": 39, "stock": 30},
        {"name": "保温杯", "price": 89, "stock": 12},
        {"name": "玻璃杯", "price": 19, "stock": 80},
    ])
    print(f"  批量插入 {len(r2.inserted_ids)} 条")
    assert inventory.count_documents({}) == 4

    # ---------- R: 读取 ----------
    print("\n" + "=" * 56)
    print("R 读取 find / find_one")
    print("  find 返回游标, 可 for 迭代:")
    for item in inventory.find():
        print("    -", item["name"], "价格", item["price"])
    one = inventory.find_one({"name": "保温杯"})
    assert one["price"] == 89
    print(f"  find_one -> 保温杯 price={one['price']}")

    # sort 排序: 价格从低到高
    cheap_first = list(inventory.find().sort("price", 1))
    assert cheap_first[0]["name"] == "玻璃杯"
    print("  find().sort('price', 1) 最便宜的是:", cheap_first[0]["name"])

    # ---------- U: 更新 ----------
    print("\n" + "=" * 56)
    print("U 更新 update_one / update_many")
    up1 = inventory.update_one({"name": "玻璃杯"}, {"$set": {"stock": 100}})
    assert inventory.find_one({"name": "玻璃杯"})["stock"] == 100
    print(f"  update_one 匹配 {up1.matched_count} 条, 修改 {up1.modified_count} 条")

    # 用 $inc 数值增减
    inventory.update_one({"name": "保温杯"}, {"$inc": {"stock": -2}})
    assert inventory.find_one({"name": "保温杯"})["stock"] == 10
    print("  保温杯卖出 2 个, 库存 12 ->", inventory.find_one({"name": "保温杯"})["stock"])

    upall = inventory.update_many({}, {"$inc": {"stock": 1}})
    assert inventory.count_documents({}) == upall.modified_count
    print(f"  update_many({{}}, $inc stock+1) 改了全表 {upall.modified_count} 条")

    # ---------- D: 删除 ----------
    print("\n" + "=" * 56)
    print("D 删除 delete_one / delete_many")
    del1 = inventory.delete_one({"name": "玻璃杯"})
    assert del1.deleted_count == 1
    print(f"  delete_one 删除 {del1.deleted_count} 条")
    delall = inventory.delete_many({"stock": {"$lt": 40}})   # 库存<40(mark杯50/保温杯10)
    print(f"  delete_many(stock<40) 删除 {delall.deleted_count} 条")
    assert inventory.count_documents({}) == 1

    print("\n剩余集合:")
    for item in inventory.find():
        print("   ", item)

    print("\nCRUD 全流程断言通过 => 你已掌握 MongoDB 增删改查 ✓")


if __name__ == "__main__":
    main()