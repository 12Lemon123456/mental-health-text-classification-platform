"""
固定文件名结果产物（便于答辩/检查 results/ 目录）：

- tables/model_performance.csv      汇总各实验 *summary.csv
- tables/stability_results.csv      稳定性 per-seed 表（无则占位）
- figures/confusion_matrix.png      当前实验混淆矩阵图
- figures/stability_plot.png        稳定性折线图（优先）
- figures/model_compare.png         多模型指标对比柱状图
- predictions/predictions_manifest.csv  各实验 OOF 预测文件索引
- logs/latest_run.log               最近一次运行的日志副本
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd

from ..visualization.plot_metrics import plot_model_bar_comparison


def _write_placeholder_figure(path: Path, msg: str, dpi: int) -> None:
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.text(0.5, 0.5, msg, ha="center", va="center", fontsize=10)
    ax.axis("off")
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=dpi)
    plt.close()


def _dedupe_summaries(tables_dir: Path) -> pd.DataFrame:
    """合并所有 *summary.csv（同 experiment 保留最新一次）。"""
    paths = sorted(
        tables_dir.glob("*_summary.csv"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    seen: set[str] = set()
    frames: list[pd.DataFrame] = []
    for path in paths:
        stem = path.stem
        if not stem.endswith("_summary"):
            continue
        exp = stem[: -len("_summary")]
        if exp in seen:
            continue
        seen.add(exp)
        try:
            df = pd.read_csv(path)
            if df.empty:
                continue
            df = df.copy()
            df.insert(0, "experiment_id", exp)
            frames.append(df)
        except Exception:
            continue
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _latest_matching(directory: Path, pattern: str) -> Path | None:
    paths = list(directory.glob(pattern))
    if not paths:
        return None
    return max(paths, key=lambda p: p.stat().st_mtime)


def write_canonical_outputs(
    paths: dict[str, Path],
    experiment_name: str,
    stability_df: pd.DataFrame | None,
    cfg: dict[str, Any],
    log_file: Path | None = None,
) -> None:
    """在 results/ 下写入/复制固定文件名产物。"""
    root = paths["root"]
    tables = paths["tables"]
    figures = paths["figures"]
    pred_dir = paths["predictions"]
    logs_dir = paths["logs"]
    dpi = int(cfg.get("output", {}).get("figure_dpi", 150))

    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    pred_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    # 1) model_performance.csv — 全实验 summary 聚合
    agg = _dedupe_summaries(tables)
    if len(agg):
        agg.to_csv(tables / "model_performance.csv", index=False, encoding="utf-8-sig")
    else:
        pd.DataFrame(
            columns=[
                "experiment_id",
                "accuracy_mean",
                "accuracy_std",
                "precision_macro_mean",
                "precision_macro_std",
                "recall_macro_mean",
                "recall_macro_std",
                "f1_macro_mean",
                "f1_macro_std",
            ]
        ).to_csv(tables / "model_performance.csv", index=False, encoding="utf-8-sig")

    # 2) stability_results.csv（仅当本次运行做了稳定性分析时写入；否则占位表头）
    if stability_df is not None and len(stability_df) > 0:
        stability_df.to_csv(tables / "stability_results.csv", index=False, encoding="utf-8-sig")
    else:
        pd.DataFrame(
            columns=[
                "seed",
                "accuracy_mean",
                "accuracy_std",
                "f1_macro_mean",
                "f1_macro_std",
            ]
        ).to_csv(tables / "stability_results.csv", index=False, encoding="utf-8-sig")

    # 3) figures — 混淆矩阵
    src_cm = figures / f"{experiment_name}_confusion_matrix.png"
    if src_cm.is_file():
        shutil.copy2(src_cm, figures / "confusion_matrix.png")
    else:
        fallback = _latest_matching(figures, "*_confusion_matrix.png")
        if fallback and fallback.is_file():
            shutil.copy2(fallback, figures / "confusion_matrix.png")
    if not (figures / "confusion_matrix.png").is_file():
        _write_placeholder_figure(
            figures / "confusion_matrix.png",
            "未找到混淆矩阵图（请确认实验已生成 *_confusion_matrix.png）",
            dpi,
        )

    # 4) stability_plot.png — 优先折线
    for name in (
        f"{experiment_name}_stability_line.png",
        f"{experiment_name}_stability_box.png",
        f"{experiment_name}_stability_bar.png",
    ):
        p = figures / name
        if p.is_file():
            shutil.copy2(p, figures / "stability_plot.png")
            break
    else:
        fb = _latest_matching(figures, "*_stability_line.png")
        if fb and fb.is_file():
            shutil.copy2(fb, figures / "stability_plot.png")
    if not (figures / "stability_plot.png").is_file():
        _write_placeholder_figure(figures / "stability_plot.png", "暂无稳定性折线图（需 configs 中 stability.enabled 且 model.family=ml）", dpi)

    # 5) model_compare.png — 由聚合表重绘（多模型对比）
    if len(agg) and "f1_macro_mean" in agg.columns:
        try:
            names = agg["experiment_id"].astype(str).tolist()
            plot_model_bar_comparison(
                model_names=names,
                accuracy=agg["accuracy_mean"].tolist(),
                f1=agg["f1_macro_mean"].tolist(),
                out_path=figures / "model_compare.png",
                dpi=dpi,
            )
        except Exception:
            src_bar = figures / f"{experiment_name}_paper_model_bar.png"
            if src_bar.is_file():
                shutil.copy2(src_bar, figures / "model_compare.png")
            else:
                fb = _latest_matching(figures, "*_paper_model_bar.png")
                if fb and fb.is_file():
                    shutil.copy2(fb, figures / "model_compare.png")
    else:
        src_bar = figures / f"{experiment_name}_paper_model_bar.png"
        if src_bar.is_file():
            shutil.copy2(src_bar, figures / "model_compare.png")
        else:
            fb = _latest_matching(figures, "*_paper_model_bar.png")
            if fb and fb.is_file():
                shutil.copy2(fb, figures / "model_compare.png")
    if not (figures / "model_compare.png").is_file():
        _write_placeholder_figure(
            figures / "model_compare.png",
            "暂无模型对比图（需至少一次完整实验以生成指标）",
            dpi,
        )

    # 6) predictions 清单
    manifest_rows: list[dict[str, Any]] = []
    for p in sorted(pred_dir.glob("*_oof_predictions.csv")):
        try:
            n = int(pd.read_csv(p).shape[0])
        except Exception:
            n = -1
        manifest_rows.append(
            {
                "experiment_id": p.stem.replace("_oof_predictions", ""),
                "filename": p.name,
                "n_rows": n,
            }
        )
    pd.DataFrame(manifest_rows).to_csv(
        pred_dir / "predictions_manifest.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # 7) logs/latest_run.log
    if log_file is not None and log_file.is_file():
        shutil.copy2(log_file, logs_dir / "latest_run.log")
    else:
        latest = _latest_matching(logs_dir, "*.log")
        if latest and latest.is_file():
            shutil.copy2(latest, logs_dir / "latest_run.log")
