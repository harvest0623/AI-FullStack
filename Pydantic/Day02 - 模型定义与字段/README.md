# Day02 - 模型定义与字段

> 本章节掌握 Pydantic 模型字段的完整能力。理解必填/可选与默认值、`Field()` 约束、别名（alias）、字段元数据，以及如何用 `TypeAdapter` 校验独立的值。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 字段注解](#21-字段注解)
  - [2.2 必填、可选与默认值](#22-必填可选与默认值)
  - [2.3 Field() 通用约束](#23-field-通用约束)
  - [2.4 各类型专用约束](#24-各类型专用约束)
  - [2.5 别名 alias](#25-别名-alias)
  - [2.6 字段元数据与描述](#26-字段元数据与描述)
  - [2.7 默认工厂 default_factory](#27-默认工厂-default_factory)
- [三、核心概念解析](#三核心概念解析）
  - [3.1 必填 vs 可选语义](#31-必填-vs-可选语义)
  - [3.2 Field 与类型注解的组合](#32-field-与类型注解的组合)
  - [3.3 别名与序列化别名](#33-别名与序列化别名)
- [四、关键知识点总结](#四关键知识点总结）
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **区分必填、可选与默认值**。
2. **使用 `Field()`** 添加大小/长度/范围约束。
3. **配置别名（alias）** 兼容外部数据命名。
4. **使用 `default_factory`** 提供动态默认值。
5. **添加 `description`/`examples`** 等元数据。

---

## 二、理论知识

### 2.1 字段注解

每个字段用一个类型注解声明，Pydantic 据此校验：

```python
class Item(BaseModel):
    name: str          # 必填
    price: float       # 必填
    tags: list[str] = []   # 可选, 默认空列表
```

### 2.2 必填、可选与默认值

```python
class User(BaseModel):
    name: str                    # 必填(无默认)
    age: int | None = None       # 可选(可 None)
    city: str = "未知"            # 可选(有默认)
```

- 无默认值 → 必填。
- 给默认值或有 `| None` → 可选。
- 表意：标注 `Optional[str]` 或 `str | None` 表示可空。

### 2.3 Field() 通用约束

```python
from pydantic import BaseModel, Field

class Person(BaseModel):
    name: str = Field(min_length=2, max_length=20)   # 长度
    age: int = Field(ge=0, le=150)                    # 数值范围
    email: str = Field(default="", description="邮箱")
```

常用 `Field` 参数：`default`、`min_length`、`max_length`、`gt/ge/lt/le`、`pattern`（正则）、`description`、`examples`、`alias`、`frozen`、`repr`。

### 2.4 各类型专用约束

- 数值：`gt`/`ge`（大于/≥）、`lt`/`le`（小于/≤）、`multiple_of`。
- 字符串：`min_length`、`max_length`、`pattern`（正则）。
- 集合：`min_items`、`max_items`（v2 中为容器用 min_length）。
- 也常与 `Annotated` 组合（见 Day03）。

### 2.5 别名 alias

外部输入字段名不同，用 `alias` 映射：

```python
class User(BaseModel):
    user_id: int = Field(alias="userId")     # 输入用 "userId"
    user_name: str = Field(alias="userName")

# v2 默认会用别名解析
u = User.model_validate({"userId": 1, "userName": "x"})
# 序列化默认用原名, 可用 by_alias=True 用别名
u.model_dump(by_alias=True)   # {'userId': 1, 'userName': 'x'}
```

`validation_alias` 只影响解析，`serialization_alias` 只影响序列化。

### 2.6 字段元数据与描述

```python
class Item(BaseModel):
    name: str = Field(
        description="商品名",
        examples=["耳机"],
        title="商品",
    )
```

这些会写入 JSON Schema（`model_json_schema()`），供文档与前端契约使用。

### 2.7 默认工厂 default_factory

默认值若需每次新建对象（如空列表），用工厂避免共享可变默认值：

```python
from uuid import uuid4

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    items: list[str] = Field(default_factory=list)   # 每次独立列表
```

`default_factory` 接受可调用对象，每次实例化新建。

---

## 三、核心概念解析

### 3.1 必填 vs 可选语义

```python
name: str              # 必填, 必须提供
city: str = "北京"      # 可选, 缺省用默认
city: str | None = None # 可选, 显式可空
```

注意 `str | None` 不带默认时是「必填但允许 None」，语义要分清。

### 3.2 Field 与类型注解的组合

`Field()` 补充类型无法表达的约束：

```python
age: int = Field(ge=0, le=200)      # 类型(int) + 约束(范围)
code: str = Field(pattern=r"^[A-Z]{3}$")
```

类型管「是什么」，Field 管「多严」。

### 3.3 别名与序列化别名

- `alias`：解析与序列化都用（默认序列化是否用别名看 `by_alias`）。
- `validation_alias`：只用于解析。
- `serialization_alias`：只用于序列化。

生产接口常因命名规范不同（PascalCase JSON vs snake_case 字段）而需别名。

---

## 四、关键知识点总结

- **必填/可选**：无默认=必填；有默认或 `| None`=可选。
- **Field()**：长度、范围、正则、默认、描述、别名等约束。
- **alias**：映射外部字段名；`by_alias=True` 序列化。
- **default_factory**：动态创建的默认值（列表用 `list`）。
- **元数据**：description/examples 进入 JSON Schema。

---

## 五、实战练习

### 练习一：01-field-constraints.py —— 字段约束

**任务描述**：用 Field 添加长度/范围/默认/正则，包含正常与失败用例。

**运行方式**

```bash
python "Day02 - 模型定义与字段/Code/01-field-constraints.py"
```

### 练习二：02-alias-default-factory.py —— 别名与默认工厂

**任务描述**：配置 alias、default_factory、`by_alias` 序列化。

**运行方式**

```bash
python "Day02 - 模型定义与字段/Code/02-alias-default-factory.py"
```

### 练习三：尝试

定义一个 `Order` 模型（order_no 正则、amount ge=0、created_at 默认 now、items 默认空 list），跑通校验。

---

## 下节预告

下一节 **Day03** 将进入 **类型与验证器**：掌握 datetime/date、enum、Literal、Union 及 `Annotated` + `AfterValidator`/`BeforeValidator`。