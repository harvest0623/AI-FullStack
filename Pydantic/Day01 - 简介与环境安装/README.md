# Day01 - 简介与环境安装

> 本章节从「Pydantic 到底是什么」出发，理解它为何成为 Python 数据校验的标准库。掌握 Pydantic v2 的安装、首个 `BaseModel` 模型、自动校验与类型转换，以及 `ValidationError` 异常的处理。

---

## 目录

- [一、学习目标](#一学习目标)
- [二、理论知识](#二理论知识)
  - [2.1 Pydantic 是什么](#21-pydantic-是什么)
  - [2.2 v1 vs v2](#22-v1-vs-v2)
  - [2.3 安装与版本验证](#23-安装与版本验证)
  - [2.4 首个 BaseModel](#24-首个-basemodel)
  - [2.5 自动校验与类型转换](#25-自动校验与类型转换)
  - [2.6 ValidationError 与异常处理](#26-validationerror-与异常处理)
  - [2.7 与 AI 全栈的关系](#27-与-ai-全栈的关系)
- [三、核心概念解析](#三核心概念解析)
  - [3.1 声明式 vs 命令式校验](#31-声明式-vs-命令式校验)
  - [3.2 Pydantic v2 性能](#32-pydantic-v2-性能)
  - [3.3 与 dataclass / typing 对比](#33-与-dataclass--typing-对比)
- [四、关键知识点总结](#四关键知识点总结)
- [五、实战练习](#五实战练习)

---

## 一、学习目标

完成本节内容后，你应当能够：

1. **描述 Pydantic 定位**与使用价值。
2. **安装并验证** Pydantic v2。
3. **定义 BaseModel** 并实例化。
4. **理解自动校验与类型转换**。
5. **正确处理 ValidationError**。

---

## 二、理论知识

### 2.1 Pydantic 是什么

Pydantic 是一个基于 **Python 类型注解** 做数据校验与解析的库。你只需用类型注解声明「数据应该长什么样」，它自动完成：

- **校验**：传入数据是否符合类型约束。
- **转换**：把可转换的输入（如字符串 "18"）自动转成目标类型（int 18）。
- **序列化**：把对象转成字典 / JSON。

它是 **FastAPI**、**LangChain**、**LlamaIndex** 等框架的底层依赖，几乎所有现代 Python 后端都在用它。

### 2.2 v1 vs v2

Pydantic v2（2023 发布）相比 v1 有重大变化：

| 项 | v1 | v2 |
| --- | --- | --- |
| 核心 | Python 实现 | Rust (pydantic-core) 实现，更快 |
| 转字典 | `model.dict()` | `model.model_dump()` |
| 解析 | `Model.parse_obj(d)` | `Model.model_validate(d)` |
| 解析 JSON | `parse_raw` | `model_validate_json` |
| 验证器 | `@validator` | `@field_validator` / `@model_validator` |
| 模型配置 | `class Config` | `model_config = ConfigDict(...)` |

本模块**统一使用 v2 语法**。

### 2.3 安装与版本验证

```bash
pip install "pydantic>=2.0"

# 验证
python -c "import pydantic; print(pydantic.__version__)"
# 应输出 2.x
```

### 2.4 首个 BaseModel

```python
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int
    email: str

u = User(name="Alice", age="28", email="a@x.com")
print(u)            # name='Alice' age=28 email='a@x.com'
```

只需继承 `BaseModel` 并写字段注解，构造时就自动完成校验与转换。

### 2.5 自动校验与类型转换

Pydantic 会尽力把输入转成目标类型：

```python
u = User(name="Bob", age="30", email="b@x.com")   # age: str "30" -> int 30
assert u.age == 30   # 已是 int

# {
#   也支持从字典构造
d = {"name": "C", "age": 22, "email": "c@x.com"}
u2 = User.model_validate(d)
```

无法转换时会抛 `ValidationError`。

### 2.6 ValidationError 与异常处理

```python
from pydantic import ValidationError

try:
    User(name="Alice", age="hello", email="a@x.com")   # age 无法转 int
except ValidationError as e:
    print(e)
    # 1 validation error for User
    # age -> value is not a valid integer
```

`e.errors()` 返回结构化错误列表，便于程序化处理。

### 2.7 与 AI 全栈的关系

- **FastAPI**：请求体自动用 Pydantic 校验，响应用 `response_model` 约束。
- **LLM 结构化输出**：让模型输出 JSON，再用 Pydantic 解析为类型安全对象。
- **配置管理**：用 Pydantic 声明环境变量/配置模型。

---

## 三、核心概念解析

### 3.1 声明式 vs 命令式校验

- **命令式**：手写 `if`/`try` 逐字段判断，易漏、难维护。
- **声明式**：用类型注解声明形状，库负责校验。Pydantic 是声明式代表，代码更简洁安全。

### 3.2 Pydantic v2 性能

v2 用 Rust（pydantic-core）实现校验核心，比 v1 快约 5~50 倍，与手写校验相当甚至更快，因此可以放心在高频请求中使用。

### 3.3 与 dataclass / typing 对比

- `dataclass`：轻量容器，**不做**校验与转换。
- `typing` 只是注解，运行时不生效。
- Pydantic 在两者之上加入了**运行时校验、解析、序列化**，功能最强。

---

## 四、关键知识点总结

- **Pydantic**：基于类型注解的数据校验/解析/序列化库。
- **v2 语法**：`model_dump`、`model_validate`、`@field_validator`、`ConfigDict`。
- **BaseModel**：继承后写字段注解即得自动校验。
- **自动转换**：可转换输入自动转目标类型。
- **ValidationError**：校验失败抛异常，`e.errors()` 有结构化错误。
- **生态**：FastAPI / LangChain 底层依赖。

---

## 五、实战练习

### 练习一：00-environment-check.py —— 环境检查

**任务描述**：验证 Python、Pydantic 版本。

**运行方式**

```bash
python "Day01 - 简介与环境安装/Code/00-environment-check.py"
```

### 练习二：01-hello-model.py —— 首个模型

**任务描述**：定义 User 模型，演示构造、类型转换、字典构造。

**运行方式**

```bash
python "Day01 - 简介与环境安装/Code/01-hello-model.py"
```

### 练习三：02-validation-error.py —— 异常处理

**任务描述**：故意传错类型，打印 `ValidationError` 与错误结构。

**运行方式**

```bash
python "Day01 - 简介与环境安装/Code/02-validation-error.py"
```

### 练习四：尝试

给 `Product` 加 `price: float`、`stock: int`，故意把 `stock` 传成 `"五"`，观察报错信息。

---

## 下节预告

下一节 **Day02** 将进入 **模型定义与字段**：掌握必填/可选、默认值、`Field()` 约束、别名（alias）与字段元数据。