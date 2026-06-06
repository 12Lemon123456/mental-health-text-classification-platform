"""
论文级结果导出：汇总表（CSV/XLSX）与对比图。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..visualization.plot_metrics import plot_model_bar_comparison


def export_paper_bundle(
    cfg: dict[str, Any],
    paths: dict[str, Path],
    rows: list[dict[str, Any]],
    stability_df: pd.DataFrame | None,
    focus_pairs_df: pd.DataFrame | None,
    experiment_name: str,
) -> None:
    """
    rows: 每项含 model_name, feature_type, accuracy_mean, accuracy_std, f1_macro_mean, f1_macro_std
    由 main 在单次或多次实验后组装。
    """
    tables = paths["tables"]
    figures = paths["figures"]
    dpi = int(cfg.get("output", {}).get("figure_dpi", 150))

    df_main = pd.DataFrame(rows) if rows else pd.DataFrame()
    if len(df_main):
        df_main["accuracy_str"] = df_main.apply(
            lambda r: f"{r['accuracy_mean']:.4f} ± {r['accuracy_std']:.4f}",
            axis=1,
        )
        df_main["f1_str"] = df_main.apply(
            lambda r: f"{r['f1_macro_mean']:.4f} ± {r['f1_macro_std']:.4f}",
            axis=1,
        )
        out_csv = tables / f"{experiment_name}_paper_model_comparison.csv"
        df_main.to_csv(out_csv, index=False, encoding="utf-8-sig")
        try:
            df_main.to_excel(tables / f"{experiment_name}_paper_model_comparison.xlsx", index=False)
        except Exception:
            pass

        plot_model_bar_comparison(
            model_names=df_main["model_name"].tolist(),
            accuracy=df_main["accuracy_mean"].tolist(),
            f1=df_main["f1_macro_mean"].tolist(),
            out_path=figures / f"{experiment_name}_paper_model_bar.png",
            dpi=dpi,
        )

    if stability_df is not None and len(stability_df):
        stability_df.to_csv(tables / f"{experiment_name}_paper_stability.csv", index=False, encoding="utf-8-sig")
        try:
            stability_df.to_excel(tables / f"{experiment_name}_paper_stability.xlsx", index=False)
        except Exception:
            pass

    if focus_pairs_df is not None and len(focus_pairs_df):
        focus_pairs_df.to_csv(
            tables / f"{experiment_name}_paper_focus_pairs.csv",
            index=False,
            encoding="utf-8-sig",
        )
        try:
            focus_pairs_df.to_excel(
                tables / f"{experiment_name}_paper_focus_pairs.xlsx",
                index=False,
            )
        except Exception:
            pass

    # 特征类型对比（若 rows 含 feature_type）
    if len(df_main) > 0 and "feature_type" in df_main.columns:
        agg = (
            df_main.groupby("feature_type")[["accuracy_mean", "f1_macro_mean"]]
            .mean()
            .reset_index()
        )
        agg.to_csv(tables / f"{experiment_name}_paper_feature_type.csv", index=False, encoding="utf-8-sig")
