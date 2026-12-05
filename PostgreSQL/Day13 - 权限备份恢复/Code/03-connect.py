"""
文件名称: 03-connect.py
文件用途: Day13 Python 连接 PostgreSQL（psycopg2）
         演示连接、查询、参数化写入、事务管理
执行方式:
  pip install psycopg2-binary
  python "Day13 - 权限备份恢复/Code/03-connect.py"
"""
import psycopg2

# 连接参数（按实际修改）
CONN = dict(
    host="localhost",
    port=5432,
    dbname="mydb",
    user="postgres",
    password="postgres",  # 改成实际密码
)


def main():
    # with 语句自动管理连接与事务
    with psycopg2.connect(**CONN) as conn:
        # 默认每语句 auto-commit 需显式提交；用 with 块结束时若无异常会提交
        with conn.cursor() as cur:
            # 1. 查询
            cur.execute("SELECT version();")
            print("PG 版本:", cur.fetchone()[0])

            # 2. 确保演示表存在
            cur.execute("""
                DROP TABLE IF EXISTS visitor;
                CREATE TABLE visitor (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT now()
                );
            """)

            # 3. 参数化写入（防止 SQL 注入，使用 %s 占位）
            names = ["Alice", "Bob", "Carol", "丹"]
            cur.executemany(
                "INSERT INTO visitor(name) VALUES (%s);",
                [(n,) for n in names],
            )

            # 4. 查询并打印
            cur.execute("SELECT id, name, created_at FROM visitor ORDER BY id;")
            for row in cur.fetchall():
                print(row)

            # 5. 统计
            cur.execute("SELECT COUNT(*) FROM visitor;")
            print("行数:", cur.fetchone()[0])

    # 离开 with 块即提交事务；若抛出异常会回滚
    print("连接与操作完成。")


if __name__ == "__main__":
    main()