# ============================================================
# 文件名称: 01-field-constraints.py
# 文件用途: Day02 Field 字段约束
#           演示长度、范围、正则、默认值/缺省
# 运行方式: python 01-field-constraints.py
# ============================================================
from pydantic import BaseModel, Field, ValidationError


class Person(BaseModel):
    name: str = Field(min_length=2, max_length=20, description="姓名")
    age: int = Field(ge=0, le=150, description="年龄范围0-150")
    code: str = Field(pattern=r"^[A-Z]{3}$", description="三位大写字母编码")
    city: str = Field(default="北京", description="城市, 缺省北京")
    score: float = Field(default=0.0, ge=0, le=100, description="分数0-100")


def main():
    # 1. 正常用例
    p = Person(name="Alice", age=28, code="ABC", city="上海", score=88.5)
    print("正常:", p)

    # 2. 缺省默认值
    p2 = Person(name="Bob", age=30, code="XYZ")
    print("缺省默认:", p2, "| city =", p2.city, "| score =", p2.score)

    # 3. 类型转换(String -> int/float)
    p3 = Person(name="Carol", age="22", code="QWE", score="95")
    print("类型转换 age:", type(p3.age).__name__, p3.age)

    # 4. 失败用例: 收集各类 ValidationError
    failures = [
        dict(name="A", age=28, code="ABC"),            # name 太短
        dict(name="Alice", age=200, code="ABC"),       # age 超出
        dict(name="Alice", age=28, code="abc"),        # code 正则不匹配(小写)
        dict(name="Alice", age=28, code="ABC", score=101),  # score 超出
    ]
    for data in failures:
        try:
            Person.model_validate(data)
            print("?? 未报错:", data)
        except ValidationError as e:
            err = e.errors()[0]
            print(f"拒绝 {list(data.keys())} -> {err['loc']} {err['msg']}")


if __name__ == "__main__":
    main()