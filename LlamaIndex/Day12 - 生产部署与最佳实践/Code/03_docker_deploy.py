# -*- coding: utf-8 -*-
"""
03_docker_deploy.py - Docker 部署配置生成器

用途：为 DataIQ 服务自动生成一套完整的容器化部署配置：
    - Dockerfile（多阶段构建，减小镜像体积）
    - docker-compose.yml（环境变量注入 + 数据卷 + 健康检查）
    - .dockerignore
    - requirements.txt

生成后即可：
    docker compose up -d --build
    curl http://localhost:8000/health

运行：python 03_docker_deploy.py   （在指定输出目录生成文件）
"""
import os
from pathlib import Path


# 各配置文件内容（模板字符串）
DOCKERFILE = r"""# ---------- 阶段一：构建期 --------------
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- 阶段二：运行期（多阶段，体积更小）----------
FROM python:3.12-slim
WORKDIR /app
# 从构建期拷贝已装好的依赖
COPY --from=builder /install /usr/local
ENV PYTHONUNBUFFERED=1
# 业务代码
COPY . /app
# 索引/向量库持久化目录（容器重建不丢失）
VOLUME ["/app/storage"]
EXPOSE 8000
# 健康检查：调用 /health 探活
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').getcode()==200 else 1)"
# 启动指令（可并行多 worker）
CMD ["uvicorn", "02_fastapi_service:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
"""

DOCKERCOMPOSE = r"""# DataIQ 容器编排：环境变量注入 + 数据卷 + 健康检查
version: "3.9"

services:
  dataiq:
    build: .
    container_name: dataiq-api
    ports:
      - "8000:8000"
    environment:
      # 由外部 .env 注入（避免写入镜像）
      OPENAI_API_KEY: ${OPENAI_API_KEY:?请设置 OPENAI_API_KEY}
    volumes:
      # 持久化索引/向量数据
      - ./storage:/app/storage
    healthcheck:
      test: ["CMD", "python", "-c",
             "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').getcode()==200 else 1)"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped
"""

DOCKERIGNORE = r"""# 排除构建无关文件
__pycache__/
*.pyc
.venv/
venv/
.git/
.env/
*.log
storage/
"""

REQUIREMENTS = r"""# DataIQ 运行时依赖
llama-index>=0.6
llama-index-readers-file
llama-index-embeddings-openai
python-dotenv
pydantic
fastapi
uvicorn
pyyaml
"""


class DockerDeployGenerator:
    """生成 Docker 部署所需配置文件。"""

    def __init__(self, out_dir: str = ".") -> None:
        self.out_dir = Path(out_dir)
        self.files = {
            "Dockerfile": DOCKERFILE,
            "docker-compose.yml": DOCKERCOMPOSE,
            ".dockerignore": DOCKERIGNORE,
            "requirements.txt": REQUIREMENTS,
        }

    def generate(self) -> list[str]:
        """写出所有部署文件，返回生成的文件路径列表。"""
        self.out_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for name, content in self.files.items():
            path = self.out_dir / name
            path.write_text(content, encoding="utf-8")
            written.append(str(path.resolve()))
            print(f"[生成] {path.resolve()}")
        return written


if __name__ == "__main__":
    DockerDeployGenerator(out_dir=".").generate()