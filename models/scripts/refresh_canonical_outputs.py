#!/usr/bin/env python3
"""
不重新训练，仅根据 results/tables 下已有 *summary.csv 等重新生成
tables/model_performance.csv、figures/* 固定文件名、predictions_manifest、logs/latest_run.log。

用法（项目根）: python scripts/refresh_canonical_outputs.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from src.utils.config import load_config, ensure_dirs
from src.utils.canonical_outputs import write_canonical_outputs


def main() -> None:
    cfg = load_config(ROOT / "configs" / "base.yaml", configs_dir=ROOT / "configs")
    paths = ensure_dirs(cfg, ROOT)
    tables = paths["tables"]
    stab_path = _latest_matching(tables, "*_stability_per_seed.csv")
    stability_df = None
    if stab_path and stab_path.is_file():
        try:
            stability_df = pd.read_csv(stab_path)
        except Exception:
            pass
    write_canonical_outputs(
        paths,
        experiment_name="refresh",
        stability_df=stability_df,
        cfg=cfg,
        log_file=_latest_log(paths["logs"]),
    )
    print("已刷新固定文件名产物 ->", paths["root"])


def _latest_matching(directory: Path, pattern: str) -> Path | None:
    paths = list(directory.glob(pattern))
    if not paths:
        return None
    return max(paths, key=lambda p: p.stat().st_mtime)


def _latest_log(logs: Path) -> Path | None:
    fs = list(logs.glob("*.log"))
    if not fs:
        return None
    return max(fs, key=lambda p: p.stat().st_mtime)


if __name__ == "__main__":
    main()
