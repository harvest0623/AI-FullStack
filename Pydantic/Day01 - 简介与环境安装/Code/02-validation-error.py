# ============================================================
# 文件名称: 02-validation-error.py
# 文件用途: Day01 异常处理
#           故意传错类型, 观察 ValidationError 与错误结构
# 运行方式: python 02-validation-error.py
# ============================================================
from pydantic import BaseModel, ValidationError


class User(BaseModel):
    name: str
    age: int


def main():
    # 1. 无法转换时抛 ValidationError
    try:
        User(name="Alice", age="not-a-number")
    except ValidationError as e:
        print("裸异常信息:")
        print(e)
        print("\nerrors() 结构化错误:")
        for err in e.errors():
            print("  ", err)

    # 2. 缺少必填字段
    try:
        User(age=20)   # 缺 name
    except ValidationError as e:
        print("\n缺少字段错误:")
        print(e)

    # 3. 同时多个错误(用模型捕获并全部打印)
    try:
        User(name="", age="oops")   # name 为空(后续 Day 用 min_length 约束)
    except ValidationError as e:
        print("\n多字段错误:")
        for err in e.errors():
            loc = ".".join(map(str, err["loc"]))
            print(f"  字段={loc} 类型={err['type']} 信息={err['msg']}")


if __name__ == "__main__":
    main()