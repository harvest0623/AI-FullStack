"""
Day08 练习：关联设计 (嵌入 embed vs 引用 reference)
=================================================
MongoDB 不像关系库用外键+JOIN, 而是用两种数据建模:
  嵌入 embed    把相关数据直接存进文档里      (读快, 适合"一起取、不常改")
  引用 reference 存对方 _id, 需要时再查      (省空间, 适合"独立、常改")

在"作者作者 posts"场景对比两种写法, 并用"模拟 lookup"手工把引用连起来。

运行:
  python "Day08 - 关联设计/Code/08-modeling.py"
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mock_pymongo import MongoClient


def main() -> None:
    client = MongoClient()
    print("=" * 56)
    print("A) 嵌入(embed): 文章直接带上作者信息(一份整体取)")
    posts = client.blog.posts
    posts.drop()
    post_id = posts.insert_one({
        "title": "MongoDB 建模",
        "content": "...",
        "author": {"name": "Alice", "email": "alice@x.com"},   # 作者嵌入
    }).inserted_id
    p = posts.find_one({"_id": post_id})
    assert p["author"]["name"] == "Alice"
    print("   一次 find 就拿到文章 + 作者:", p["author"])
    print("   -> 适合: 文章和作者信息总是一起读、作者不频繁改。")

    print("\n" + "=" * 56)
    print("B) 引用(reference): 文章存 author_id, 作者独立成集合(减少冗余)")
    authors = client.blog.authors
    posts2 = client.blog.posts2
    authors.drop(); posts2.drop()
    aid = authors.insert_one({"name": "Bob", "email": "bob@x.com"}).inserted_id
    stars = posts2.insert_many([
        {"title": "入门", "author_id": aid},
        {"title": "进阶", "author_id": aid},
    ]).inserted_ids
    print(f"   作者 _id = {aid}, 两篇文章的 author_id 都指向它")
    assert posts2.count_documents({"author_id": aid}) == 2
    print("   作者信息只存 1 份, 文章通过 author_id 引用 -> 不冗余。")

    print("\n" + "=" * 56)
    print("C) 模拟 lookup: 用手工查把引用连成一篇完整结果")
    # 取第一篇文章
    p2 = posts2.find_one({"title": "入门"})
    # 用 author_id 查作者
    a2 = authors.find_one({"_id": p2["author_id"]})
    joined = {**p2, "author": {"name": a2["name"], "email": a2["email"]}}
    print("   连表后的文章:", {"title": joined["title"], "author": joined["author"]})
    assert joined["author"]["name"] == "Bob"
    print("   -> 对应真实 MongoDB 的 $lookup 聚合阶段, 此处手工模拟。")

    print("\n" + "=" * 56)
    print("对比结论:")
    print("   嵌入: 一起读、数据小、不常改 -> 一次查询, 性能佳")
    print("   引用: 独立维护、复用、单条可改 -> 需二次查询或 $lookup")
    print("\n关联设计对比断言通过 ✓")


if __name__ == "__main__":
    main()