# ============================================================
# 文件名称: 02-alias-default-factory.py
# 文件用途: Day02 别名与默认工厂
#           演示 alias / by_alias、default_factory
# 运行方式: python 02-alias-default-factory.py
# ============================================================
from uuid import uuid4
from pydantic import BaseModel, Field


class User(BaseModel):
    user_id: int = Field(alias="userId")
    user_name: str = Field(alias="userName")

    # 解析别名字段: 输入用 createdAt, 字段名 created_at
    created_at: str = Field(validation_alias="createdAt")


class Order(BaseModel):
    # default_factory: 每次实例化生成新 UUID
    order_id: str = Field(default_factory=lambda: str(uuid4()))
    # 每次独立空列表(避免共享可变默认值陷阱)
    items: list[str] = Field(default_factory=list)


def main():
    # 1. 用 alias 解析外部数据(camelCase)
    raw = {"userId": 1, "userName": "Alice", "createdAt": "2026-09-14"}
    u = User.model_validate(raw)
    print("解析后:", u)

    # 2. 序列化: 默认用字段名, by_alias 用别名
    print("默认序列化:", u.model_dump())
    print("by_alias   :", u.model_dump(by_alias=True))

    # 3. JSON 同样
    print("by_alias JSON:", u.model_dump_json(by_alias=True))

    # 4. default_factory 独立性
    o1 = Order()
    o2 = Order()
    o1.items.append("phone")
    print("order_id1:", o1.order_id)
    print("order_id2:", o2.order_id, "(不同)")
    print("o1.items:", o1.items, "| o2.items:", o2.items, "(独立)")


if __name__ == "__main__":
    main()