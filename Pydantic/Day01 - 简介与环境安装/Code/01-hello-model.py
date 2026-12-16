# ============================================================
# 文件名称: 01-hello-model.py
# 文件用途: Day01 首个 BaseModel
#           演示定义模型、自动类型转换、从字典构造
# 运行方式: python 01-hello-model.py
# ============================================================
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int          # 传入字符串会自动转 int
    email: str


def main():
    # 1. 基础构造: age 传字符串 "28", Pydantic 自动转成 int
    u = User(name="Alice", age="28", email="alice@example.com")
    print("实例:", u)
    print("age 类型:", type(u.age).__name__, "->", u.age)

    # 2. 从字典构造(常用, 如解析请求/外部数据)
    data = {"name": "Bob", "age": 30, "email": "bob@example.com"}
    u2 = User.model_validate(data)
    print("从字典:", u2)

    # 3. 转回字典
    print("转字典:", u2.model_dump())
    print("转JSON:", u2.model_dump_json())

    # 4. 访问字段
    print("姓名:", u2.name, "| 邮箱:", u2.email)


if __name__ == "__main__":
    main()