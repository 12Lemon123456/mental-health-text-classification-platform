"""
FastAPI 层对「运行时 YAML 生成器」的薄封装。
实际逻辑在 psych_text_cls_system/runtime_config_generator.py（写入 runtime_configs/）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from ..utils.path_utils import get_cls_root


def _ensure_cls_on_path() -> Path:
    """将 psych_text_cls_system 根目录加入 sys.path，以便 import runtime_config_generator。"""
    cls_root = get_cls_root()
    s = str(cls_root.resolve())
    if s not in sys.path:
        sys.path.insert(0, s)
    return cls_root


def build_temp_config(
    *,
    dataset_name: str,
    feature_type: str,
    model_type: str,
    k_fold: int,
    seed: int,
    stability_enabled: bool,
    cv_shuffle: bool,
    text_col: str | None = None,
    label_col: str | None = None,
    configs_dir: Path | None = None,
) -> tuple[Path, str]:
    """
    生成 runtime_configs/runtime_<时间戳>_xxx.yaml，返回 (绝对路径, experiment.name)。

    configs_dir 参数保留以兼容旧调用，实际输出目录由 runtime_config_generator 默认为 runtime_configs/。
    """
    _ensure_cls_on_path()
    # 延迟导入：确保 sys.path 已包含 psych_text_cls_system
    from runtime_config_generator import (  # noqa: WPS433
        RuntimeExperimentParams,
        build_runtime_config_file,
    )

    params = RuntimeExperimentParams(
        dataset_name=dataset_name,
        feature_type=feature_type,
        model_type=model_type,
        k_fold=k_fold,
        seed=seed,
        stability_enabled=stability_enabled,
        cv_shuffle=cv_shuffle,
        text_col=text_col,
        label_col=label_col,
    )
    out_dir = None
    if configs_dir is not None:
        # 若调用方显式传入目录（一般不用），则写入该目录
        out_dir = configs_dir

    return build_runtime_config_file(params, output_dir=out_dir)


def delete_temp_config(path: Path) -> None:
    """删除运行时生成的 YAML。"""
    _ensure_cls_on_path()
    from runtime_config_generator import delete_runtime_config_file  # noqa: WPS433

    delete_runtime_config_file(path)
