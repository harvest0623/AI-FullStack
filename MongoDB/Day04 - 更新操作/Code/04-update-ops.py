"""
Day04 练习：更新操作 ($set/$inc/$push/$pull/$unset)
=================================================
掌握 MongoDB 更新操作符, 在"博客文章 posts"集合上演示:
  $set     设置/新增字段
  $inc     数值增减
  $push    往数组末尾压入一项
  $pull    从数组移除匹配的项
  $addToSet 数组去重压入(集合语义)
  $unset   删除字段
每条更新都用 find_one 验证并断言。

运行:
  python "Day04 - 更新操作/Code/04-update-ops.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    posts = MongoClient().blog.posts
    posts.delete_many({})
    r = posts.insert_many([
        {"title": "MongoDB 入门", "views": 120, "likes": 8, "tags": ["数据库"]},
        {"title": "Python 技巧",  "views": 200, "likes": 15, "tags": ["python"]},
    ])
    print("插入文章:", len(r.inserted_ids), "篇\n")

    # ---------- $set 设置字段 ----------
    print("1) $set 设置/新增字段")
    posts.update_one({"title": "MongoDB 入门"}, {"$set": {"status": "published", "views": 150}})
    d = posts.find_one({"title": "MongoDB 入门"})
    assert d["status"] == "published" and d["views"] == 150
    print("   ->", d["title"], "| status =", d["status"], "| views =", d["views"])

    # ---------- $inc 数值增减 ----------
    print("\n2) $inc 数值增减")
    posts.update_one({"title": "Python 技巧"}, {"$inc": {"likes": 1, "views": 30}})
    d = posts.find_one({"title": "Python 技巧"})
    assert d["likes"] == 16 and d["views"] == 230
    print("   ->", d["title"], "| likes =", d["likes"], "| views =", d["views"])

    # ---------- $push 数组压入 ----------
    print("\n3) $push 往数组加一项")
    posts.update_one({"title": "MongoDB 入门"},
                     {"$push": {"tags": "nosql"}, "$inc": {"views": 0}})
    d = posts.find_one({"title": "MongoDB 入门"})
    assert "nosql" in d["tags"]
    print("   -> tags =", d["tags"])

    # ---------- $pull 移除数组项 ----------
    print("\n4) $pull 从数组移除匹配项")
    posts.update_one({"title": "MongoDB 入门"}, {"$pull": {"tags": "nosql"}})
    d = posts.find_one({"title": "MongoDB 入门"})
    assert "nosql" not in d["tags"]
    print("   -> 移除后 tags =", d["tags"])

    # ---------- $addToSet 去重压入 ----------
    print("\n5) $addToSet 去重压入(重复不加)")
    posts.update_one({"title": "MongoDB 入门"}, {"$addToSet": {"tags": "数据库"}})
    posts.update_one({"title": "MongoDB 入门"}, {"$addToSet": {"tags": "数据库"}})
    d = posts.find_one({"title": "MongoDB 入门"})
    assert d["tags"].count("数据库") == 1
    print("   -> 重复压入无变化, tags =", d["tags"])

    # ---------- $unset 删除字段 ----------
    print("\n6) $unset 删除字段")
    posts.update_one({"title": "Python 技巧"}, {"$unset": {"likes": ""}})
    d = posts.find_one({"title": "Python 技巧"})
    assert "likes" not in d
    print("   ->", d["title"], "现在字段:", list(d.keys()))

    # ---------- update_many 批量 ----------
    print("\n7) update_many 批量(全站浏览+1)")
    res = posts.update_many({}, {"$inc": {"views": 1}})
    assert res.modified_count == 2
    print(f"   -> 命中 {res.matched_count} 篇, 修改 {res.modified_count} 篇")

    print("\n更新操作全部断言通过 ✓")


if __name__ == "__main__":
    main()