"""
路径工具：统一解析 backend_api 与 psych_text_cls_system 的相对位置，
便于本地开发迁移（不依赖硬编码绝对路径）。
"""
from __future__ import annotations

from pathlib import Path


def get_backend_root() -> Path:
    """backend_api 包根目录（含 main.py 的上一级）。"""
    return Path(__file__).resolve().parent.parent


def get_workspace_root() -> Path:
    """
    工作区根目录：假定目录结构为 <workspace>/backend_api/...
    与 <workspace>/psych_text_cls_system/ 并列。
    """
    return get_backend_root().parent


def get_cls_root() -> Path:
    """ML models package root (contains run.py)."""
    return get_workspace_root() / "models"


def ensure_within_cls(cls_root: Path, candidate: Path) -> Path:
    """防止路径穿越；若 candidate 不在 cls_root 下则抛错（可选加强）。"""
    try:
        candidate.resolve().relative_to(cls_root.resolve())
    except ValueError as e:
        raise ValueError(f"路径必须位于实验项目目录内: {candidate}") from e
    return candidate
