"""
传统机器学习实验管线：调用 K 折 CV 并写盘结果表。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..evaluation.cv_runner import run_ml_cv


def save_ml_artifacts(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    paths: dict[str, Path],
    out: dict[str, Any],
    logger: logging.Logger,
) -> None:
    """将 run_ml_cv 返回的字典落盘（避免稳定性分析后重复训练）。"""
    exp_name = cfg.get("experiment", {}).get("name", "ml")
    fold_rows = []
    for i, fm in enumerate(out["fold_metrics"]):
        fold_rows.append({"fold": i + 1, **fm})
    df_folds = pd.DataFrame(fold_rows)
    df_folds.to_csv(paths["tables"] / f"{exp_name}_fold_metrics.csv", index=False, encoding="utf-8-sig")

    summary_row = {
        "accuracy_mean": out["accuracy_mean"],
        "accuracy_std": out["accuracy_std"],
        "precision_macro_mean": out["precision_macro_mean"],
        "precision_macro_std": out["precision_macro_std"],
        "recall_macro_mean": out["recall_macro_mean"],
        "recall_macro_std": out["recall_macro_std"],
        "f1_macro_mean": out["f1_macro_mean"],
        "f1_macro_std": out["f1_macro_std"],
    }
    _summary_path = paths["tables"] / f"{exp_name}_summary.csv"
    pd.DataFrame([summary_row]).to_csv(
        _summary_path,
        index=False,
        encoding="utf-8-sig",
    )
    logger.info(
        "[参数联调] 结果已保存 experiment_name=%s summary.csv=%s (混淆矩阵由 main 中易混分析另存)",
        exp_name,
        _summary_path.resolve(),
    )

    from ..utils.io_utils import save_predictions_csv

    save_predictions_csv(
        y_true=y_encoded.tolist(),
        y_pred=out["oof_predictions"],
        texts=df["text"].tolist(),
        path=paths["predictions"] / f"{exp_name}_oof_predictions.csv",
        label_names=label_names,
    )
    (paths["tables"] / f"{exp_name}_classification_report.txt").write_text(
        out["full_oof_report"], encoding="utf-8"
    )


def run_ml_pipeline(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    paths: dict[str, Path],
    logger: logging.Logger,
    seed: int,
) -> dict[str, Any]:
    """执行单次（单种子）ML 交叉验证并返回结果字典。"""
    out = run_ml_cv(df, y_encoded, label_names, cfg, seed=seed, paths=paths, logger=logger)
    save_ml_artifacts(df, y_encoded, label_names, cfg, paths, out, logger=logger)
    return out
