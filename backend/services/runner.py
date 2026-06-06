"""
调用 psych_text_cls_system/run.py 执行单次实验（同步子进程）。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from ..utils.path_utils import get_cls_root


def run_py_subprocess(config_rel_to_cls: str, timeout_sec: int | None = None) -> subprocess.CompletedProcess[str]:
    """
    在 psych_text_cls_system 根目录下执行：
        <当前 Python 解释器> run.py --config <相对项目根的配置路径>

    :param config_rel_to_cls: 如 configs/api_nb_xxx.yaml
    :param timeout_sec: 可选超时（秒）；BERT 等可设较大或 None 表示不限制
    :return: subprocess.CompletedProcess（需检查 returncode）
    """
    cls_root = get_cls_root()
    run_py = cls_root / "run.py"
    if not run_py.is_file():
        raise FileNotFoundError(f"未找到 run.py: {run_py}")

    cmd = [sys.executable, str(run_py), "--config", config_rel_to_cls]
    return subprocess.run(
        cmd,
        cwd=str(cls_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_sec,
        check=False,
    )
