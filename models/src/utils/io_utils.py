"""
结果保存：JSON / CSV、实验元信息。
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


def save_json(obj: Any, path: Path, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


def save_run_metadata(
    paths: dict[str, Path],
    cfg: dict[str, Any],
    extra: dict[str, Any] | None = None,
) -> Path:
    """保存本次实验的配置副本与时间戳。"""
    meta = {
        "timestamp": datetime.now().isoformat(),
        "config": cfg,
    }
    if extra:
        meta.update(extra)
    out = paths["tables"] / "run_metadata.json"
    save_json(meta, out)
    return out


def save_predictions_csv(
    y_true: list[Any],
    y_pred: list[Any],
    texts: list[str] | None,
    path: Path,
    label_names: list[str] | None = None,
) -> None:
    """保存折外或 hold-out 预测结果。"""
    df = pd.DataFrame({"y_true": y_true, "y_pred": y_pred})
    if texts is not None and len(texts) == len(y_true):
        df.insert(0, "text", texts)
    if label_names is not None:
        df["y_true_name"] = [label_names[i] if i < len(label_names) else i for i in y_true]
        df["y_pred_name"] = [label_names[i] if i < len(label_names) else i for i in y_pred]
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
