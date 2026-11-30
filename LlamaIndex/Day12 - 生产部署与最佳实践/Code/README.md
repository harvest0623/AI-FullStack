# Day12 - 生产部署与最佳实践 · 代码指南

本目录是 LlamaIndex 板块的收官综合实践，把 DataIQ 演进为可部署的生产级系统。

## 运行前置

```bash
pip install llama-index llama-index-readers-file llama-index-embeddings-openai \
            python-dotenv pydantic fastapi uvicorn pyyaml
# .env 中配置 OPENAI_API_KEY
```

## 文件清单

| 文件 | 说明 | 核心内容 |
|------|------|---------|
| `01_architecture.py` | 分层生产架构（config 加载 / Settings / 数据层 / 索引层 / 服务层） | `ProductionArchitecture` |
| `02_fastapi_service.py` | FastAPI 封装：`/query`、`/chat`、`/health`，索引预加载 | `app`、`uvicorn.run` |
| `03_docker_deploy.py` | 生成 Dockerfile（多阶段）+ docker-compose.yml + .dockerignore + requirements.txt | `DockerDeployGenerator` |
| `04_best_practices.py` | 综合实践：配置管理 + 索引持久化 + LLM 缓存 + 重试降级 + FastAPI | `create_app()` |

## 运行方式

**FastAPI 服务**（02 / 04 均可）：

```bash
python 02_fastapi_service.py                 # 直接启动，监听 0.0.0.0:8000
# 或
uvicorn 02_fastapi_service:app --reload --port 8000
```

验证：

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/query -H "Content-Type: application/json" \
     -d '{"question":"DataIQ 支持哪些支付方式？"}'
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
     -d '{"messages":[{"role":"user","content":"退款政策是几天？"}]}'
```

**架构演示**：

```bash
python 01_architecture.py     # 生成 config.yaml 并跑通查询/聊天示例
```

**Docker 部署配置生成**：

```bash
python 03_docker_deploy.py    # 输出 Dockerfile / docker-compose.yml / .dockerignore / requirements.txt
docker compose up -d --build  # 容器化部署（需在 .env 配 OPENAI_API_KEY）
```

## 版本要求

- Python 3.10+
- LlamaIndex 0.6+ / 0.7+
- FastAPI / Uvicorn / Pydantic v2

## 学习方法

1. 先跑 `01_architecture.py` 体会分层架构与配置驱动。
2. 用 `02_fastapi_service.py` 亲手起服务并 curl 三个接口。
3. `03_docker_deploy.py` 生成部署文件并尝试容器化。
4. 最后研读 `04_best_practices.py`——它把 Day01-Day11 全部知识整合为一套可落地骨架。

> 完整理论、部署清单与学习路线回顾见上级目录 `README.md`。