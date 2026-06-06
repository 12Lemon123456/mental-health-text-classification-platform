"""
FastAPI 应用入口：为 psych-healing-react 与 psych_text_cls_system 提供最小联动 API。
启动方式（在工作区根目录 Mental_illness 下）：
    python -m uvicorn backend_api.main:app --host 127.0.0.1 --port 8000 --reload
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes.experiment import router as experiment_router

app = FastAPI(
    title="Mental Health Text Classification API",
    description="FastAPI backend that orchestrates ML experiments via models/run.py",
    version="1.0.0",
)

# 允许本地 Vite 开发端口跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5188",
        "http://localhost:5188",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(experiment_router, prefix="/api")


@app.on_event("startup")
def _configure_logging() -> None:
    """确保 backend_api 模块的 INFO 日志在 uvicorn 下可见。"""
    if not logging.root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(levelname)s %(name)s: %(message)s",
        )
    # 临时 YAML 生成器在独立 logger 名下
    logging.getLogger("psych_text_cls.runtime_config").setLevel(logging.INFO)


@app.get("/")
def root() -> dict:
    """根路径提示。"""
    return {"service": "backend_api", "docs": "/docs", "health": "/api/health"}
