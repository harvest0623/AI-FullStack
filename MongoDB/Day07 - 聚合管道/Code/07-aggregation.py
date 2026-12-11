"""
Day07 练习：聚合管道 aggregation
===============================
聚合 = 把多条文档过一遍可组合的"管道", 每段只做一件事:
  $match   过滤(类似 find)
  $group   按 _id 分组, 配合 $sum/$avg/$min/$max
  $sort    排序
  $limit   取前 N
  $project 重塑/计算新字段
在"订单订单"集合上完成统计:
  1) 按用户分组统计订单数和总金额
  2) 只统计"已支付", 平均订单金额
  3) 找出金额最高的用户
演示管道顺序: match -> group -> sort -> limit。

运行:
  python "Day07 - 聚合管道/Code/07-aggregation.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    orders = MongoClient().analytics.orders
    orders.drop()
    orders.insert_many([
        {"user": "小明", "amount": 80,  "status": "已支付"},
        {"user": "小红", "amount": 150, "status": "已支付"},
        {"user": "小明", "amount": 60,  "status": "已支付"},
        {"user": "小刚", "amount": 220, "status": "已支付"},
        {"user": "小红", "amount": 40,  "status": "已取消"},
    ])

    print("=" * 56)
    print("1) 按用户分组: 订单数 + 总金额  ($group)")
    pipe = [{"$group": {"_id": "$user", "订单数": {"$sum": 1},
                        "总金额": {"$sum": "$amount"}}}]
    for row in orders.aggregate(pipe):
        print("   ", row)
    by_user = {r["_id"]: r["总金额"] for r in orders.aggregate(pipe)}
    assert by_user["小明"] == 140 and by_user["小刚"] == 220
    assert by_user["小红"] == 190

    print("\n" + "=" * 56)
    print("2) 只统计已支付 + 平均金额  ($match + $group)")
    pipe = [
        {"$match": {"status": "已支付"}},
        {"$group": {"_id": "$user",
                    "总金额": {"$sum": "$amount"},
                    "平均金额": {"$avg": "$amount"},
                    "订单数": {"$sum": 1}}},
    ]
    for row in orders.aggregate(pipe):
        print("   ", row)
    # 小明 count 2, avg 平均 (80+60)/2=70
    xiaoming = [r for r in orders.aggregate(pipe) if r["_id"] == "小明"][0]
    assert xiaoming["订单数"] == 2 and xiaoming["平均金额"] == 70

    print("\n" + "=" * 56)
    print("3) 只统计已支付, 每个用户总金额, 取最高  (match+group+sort+limit)")
    pipe = [
        {"$match": {"status": "已支付"}},
        {"$group": {"_id": "$user", "总金额": {"$sum": "$amount"}}},
        {"$sort": {"总金额": -1}},
        {"$limit": 1},
    ]
    top = orders.aggregate(pipe)[0]
    assert top["_id"] == "小刚" and top["总金额"] == 220
    print("   总金额最高的用户:", top)

    print("\n" + "=" * 56)
    print("4) $project 计算新字段(总金额含税 add 10%)")
    pipe = [
        {"$match": {"status": "已支付"}},
        {"$project": {"_id": 0, "user": 1,
                      "含税金额": {"$multiply": ["$amount", 1.1]}}},
    ]
    sample = orders.aggregate(pipe)[0]
    assert abs(sample["含税金额"] - 80 * 1.1) < 1e-6 or sample["user"] != "小明"
    for row in orders.aggregate(pipe)[:3]:
        print("   ", row)

    print("\n聚合管道全部断言通过 ✓")


if __name__ == "__main__":
    main()