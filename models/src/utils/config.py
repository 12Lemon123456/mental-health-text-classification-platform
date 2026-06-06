"""
YAML 配置加载与合并（支持 extends 继承 base 配置）。
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """递归合并字典，override 优先。"""
    out = copy.deepcopy(base)
    for k, v in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(path: str | Path, configs_dir: Path | None = None) -> dict[str, Any]:
    """
    加载 YAML 配置文件。
    若存在 extends: xxx，则先加载父配置再合并。
    """
    path = Path(path).resolve()
    if configs_dir is None:
        configs_dir = path.parent

    if not path.is_file():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ValueError(f"配置根节点必须是字典: {path}")

    extends = raw.pop("extends", None)
    if extends:
        parent_name = str(extends)
        if not parent_name.endswith(".yaml"):
            parent_name += ".yaml"
        parent_path = configs_dir / parent_name
        base_cfg = load_config(parent_path, configs_dir=configs_dir)
        return _deep_merge(base_cfg, raw)

    return raw


def ensure_dirs(cfg: dict[str, Any], project_root: Path) -> dict[str, Path]:
    """根据配置创建 results 子目录，返回路径字典。"""
    rd = project_root / cfg.get("output", {}).get("results_dir", "results")
    sub = {
        "root": rd,
        "logs": rd / "logs",
        "tables": rd / "tables",
        "figures": rd / "figures",
        "predictions": rd / "predictions",
        "checkpoints": rd / "checkpoints",
    }
    for p in sub.values():
        p.mkdir(parents=True, exist_ok=True)
    return sub
