# ============================================================
# 文件名称: 00-environment-check.py
# 文件用途: Day01 环境检查
#           验证 Python 与 Pydantic 版本
# 运行方式: python 00-environment-check.py
# ============================================================
import sys


def main():
    print("==> Python 版本")
    print(sys.version)

    try:
        import pydantic
        print("\n==> Pydantic 版本")
        print(pydantic.__version__)
        if int(pydantic.VERSION.split(".")[0]) < 2:
            print("警告: 当前为 v1, 建议安装 v2: pip install -U 'pydantic>=2.0'")
        else:
            print("OK: 使用 Pydantic v2")
    except ImportError:
        print("未安装 pydantic, 请运行:  pip install 'pydantic>=2.0'")


if __name__ == "__main__":
    main()