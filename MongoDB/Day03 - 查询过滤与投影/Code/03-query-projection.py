"""
Day03 练习：查询过滤与投影
========================
重点掌握 MongoDB 查询筛选器:
  比较操作符  : $eq $gt $gte $lt $lte $ne $in $nin
  类型/存在   : $exists
  正则        : $regex
  逻辑操作符  : $and $or $not
  投影 projection: 只取需要的字段(_id 除外)
在"员工 employees"集合上演示, 并断言验证。

运行:
  python "Day03 - 查询过滤与投影/Code/03-query-projection.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def seed(client):
    col = client.hr.employees   # client -> 库(hr) -> 集合(employees)
    col.delete_many({})
    col.insert_many([
        {"name": "阿强", "age": 30, "dept": "技术", "salary": 20000, "skills": ["python", "mongodb"]},
        {"name": "阿美", "age": 26, "dept": "技术", "salary": 16000, "skills": ["python"]},
        {"name": "阿豪", "age": 35, "dept": "产品", "salary": 24000, "skills": ["sql", "excel"]},
        {"name": "阿丽", "age": 28, "dept": "设计", "salary": 14000, "skills": ["figma"]},
        {"name": "阿宝", "age": 40, "dept": "产品", "salary": 30000, "skills": ["sql", "python"]},
    ])
    return col


def main() -> None:
    col = seed(MongoClient())
    print("=" * 56)
    print("演示集合 employees 共", col.count_documents({}), "人\n")

    # ---------- 比较操作符 ----------
    print("比较操作符:")
    r = col.count_documents({"age": {"$lt": 30}})
    print(f"  age < 30        => {r} 人");     assert r == 2
    r = col.count_documents({"age": {"$gte": 28, "$lt": 35}})
    print(f"  age 在[28,35)    => {r} 人");     assert r == 2
    r = col.count_documents({"dept": {"$ne": "技术"}})
    print(f"  dept != 技术     => {r} 人");     assert r == 3
    r = col.count_documents({"dept": {"$in": ["技术", "产品"]}})
    print(f"  dept in (技术,产品) => {r} 人");  assert r == 4

    # ---------- 存在与正则 ----------
    print("\n存在 & 正则:")
    r = col.count_documents({"skills": {"$exists": True}})
    print(f"  有 skills 字段  => {r} 人");       assert r == 5
    r = col.count_documents({"name": {"$regex": "^阿[丽宝]"}})
    print(f"  name 以 阿[丽宝] => {r} 人");       assert r == 2

    # ---------- 逻辑操作符 ----------
    print("\n逻辑操作符 $and / $or:")
    r = col.count_documents({"$or": [{"dept": "设计"}, {"salary": {"$gt": 25000}}]})
    print(f"  设计 或 薪资>25000 => {r} 人");     assert r == 2
    r = col.count_documents({"$and": [{"dept": "产品"}, {"salary": {"$gt": 25000}}]})
    print(f"  产品 且 薪资>25000 => {r} 人");     assert r == 1

    # ---------- 投影 projection ----------
    print("\n投影 projection(只取需要的字段):")
    docs = list(col.find({"dept": "技术"}, {"_id": 0, "name": 1, "salary": 1}))
    print("  技术部门(只要 name/salary):", docs)
    assert all(set(d) == {"name", "salary"} for d in docs)

    # 排除式投影: 不要 salary
    docs = list(col.find({"dept": "技术"}, {"_id": 0, "salary": 0}))
    print("  排除 salary 后第一人:", docs[0])
    assert "salary" not in docs[0] and "name" in docs[0]

    # ---------- 数组字段查询 ----------
    print("\n数组字段按元素过滤:")
    r = col.count_documents({"skills": "python"})
    print(f"  会 python 的    => {r} 人");       assert r == 3

    print("\n查询过滤与投影全部断言通过 ✓")


if __name__ == "__main__":
    main()