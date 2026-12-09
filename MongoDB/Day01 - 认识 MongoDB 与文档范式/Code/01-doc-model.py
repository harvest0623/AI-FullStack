"""
Day01 练习：认识 MongoDB 与文档范式
================================
用模拟框架演示 MongoDB 的三个核心概念:
    - 库 Database(Database) / 集合 Collection / 文档 Document
    - 文档 = JSON 风格的对象, 字段类型丰富, 结构自由(不强制统一 schema)
    - BSON 数组/嵌套对象/日期等类型
观察: 文档模型 vs 关系型表模型(MySQL) 的差异。

运行:
    python "Day01 - 认识 MongoDB 与文档范式/Code/01-doc-model.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    # ---------- 1. 连接 + 获得库与集合 ----------
    print("=" * 56)
    print("MongoDB 三层结构: 库(Database) -> 集合(Collection) -> 文档(Document)")
    client = MongoClient("127.0.0.1", 27017)
    db = client.school          # 库: 等价于关系库里的 database
    students = db.students      # 集合: 类比 MySQL 的"表", 但更自由
    print("连接对象 :", client)
    print("库对象   :", repr(db))
    print("集合对象 :", repr(students))

    # ---------- 2. 插入两条"结构不完全一致"的文档 ----------
    print("\n" + "=" * 56)
    print("关键: 文档不必有相同字段(无固定表头 schema)")
    doc1 = {"name": "小明", "age": 20, "major": "计算机", "scores": [88, 92, 95]}
    doc2 = {"name": "小红", "age": 21, "major": "数学"}            # 没有 scores
    doc3 = {"name": "小刚", "age": 19, "major": "计算机", "address": {"city": "北京"}}
    for d in (doc1, doc2, doc3):
        students.insert_one(d)

    print(f"集合现有文档数: {students.count_documents({})}")
    print("三条文档字段各异: 小明有 scores, 小红没有, 小刚多了 address。")

    # ---------- 3. 读取并展示(Bson 数据类型) ----------
    print("\n" + "=" * 56)
    print("读取全部文档(含 _id 自动生成):")
    for doc in students.find():
        print("  ", doc)

    # ---------- 4. 演示嵌套与数组(与关系型相对比) ----------
    print("\n" + "=" * 56)
    print("文档天然支持嵌套对象与数组:")
    one = students.find_one({"name": "小刚"})
    assert one["address"]["city"] == "北京"
    print("  小刚.address.city   =>", one["address"]["city"])
    xiaoming = students.find_one({"name": "小明"})
    assert xiaoming["scores"][1] == 92
    print("  小明.scores[1]      =>", xiaoming["scores"][1])

    # ---------- 5. 与关系型对比 ----------
    print("\n" + "=" * 56)
    print("SQL 胜在强约束/事务; MongoDB 胜在灵活/顺滑对接 JSON 与 AI 场景。")
    print("例如摄像头日志、用户画像这类字段经常变动的数据, 用文档模型更顺手。")

    print("\n全部断言通过 => MongoDB 文档范式理解 OK ✓")


if __name__ == "__main__":
    main()