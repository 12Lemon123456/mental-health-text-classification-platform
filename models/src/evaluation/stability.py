"""
稳定性分析：多个随机种子下重复 K 折 CV，汇总 overall mean ± std（跨种子）。

说明：
- 每个 seed 一行：该 seed 下 5 折的 accuracy_mean / f1_macro_mean（即各折指标的算术平均）
- overall_*：对上述「每 seed 一条的 mean」再算跨种子的 mean 与 std（std 默认 ddof=1，与样本标准差一致）
- accuracy_range：各 seed 的 accuracy_mean 的最大值减最小值，用于观察异常波动
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cv_runner import run_ml_cv


def _std_sample(vals: np.ndarray) -> float:
    """样本标准差；n<2 时返回 0。"""
    vals = np.asarray(vals, dtype=float)
    n = vals.size
    if n < 2:
        return 0.0
    return float(np.std(vals, ddof=1))


def run_stability_ml(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    seeds: list[int],
    paths: dict[str, Path],
    logger: logging.Logger,
) -> dict[str, Any]:
    """对每个 seed 运行一次完整 K 折 CV；保留最后一个 seed 的完整 CV 输出供后续混淆分析。"""
    per_seed: list[dict[str, Any]] = []
    last_full: dict[str, Any] | None = None
    for s in seeds:
        logger.info("========== 稳定性：seed=%s ==========", s)
        out = run_ml_cv(df, y_encoded, label_names, cfg, seed=s, paths=paths, logger=logger)
        last_full = out
        row = {
            "seed": s,
            "accuracy_mean": out["accuracy_mean"],
            "accuracy_std": out["accuracy_std"],
            "f1_macro_mean": out["f1_macro_mean"],
            "f1_macro_std": out["f1_macro_std"],
        }
        per_seed.append(row)

    df_seed = pd.DataFrame(per_seed)
    acc_m = df_seed["accuracy_mean"].values
    f1_m = df_seed["f1_macro_mean"].values

    overall = {
        "accuracy_overall_mean": float(np.mean(acc_m)),
        "accuracy_overall_std": _std_sample(acc_m),
        "f1_macro_overall_mean": float(np.mean(f1_m)),
        "f1_macro_overall_std": _std_sample(f1_m),
        "accuracy_range": float(np.max(acc_m) - np.min(acc_m)),
        "f1_macro_range": float(np.max(f1_m) - np.min(f1_m)),
        "n_seeds": int(len(seeds)),
        "n_splits_per_seed": int(cfg.get("cv", {}).get("n_splits", 5)),
        "aggregation_note": "overall_mean/std 为各 seed 的 K 折平均指标在种子间的均值与样本标准差(ddof=1)",
    }

    # 波动诊断（启发式阈值，仅作提示）
    vol_acc = overall["accuracy_range"]
    vol_f1 = overall["f1_macro_range"]
    overall["volatility_flag"] = bool(vol_acc > 0.12 or vol_f1 > 0.12)
    overall["volatility_note"] = (
        "若 volatility_flag 为 true，表示不同随机种子下平均指标极差较大，可检查数据量、类别平衡或增大样本。"
        if overall["volatility_flag"]
        else "各随机种子下平均指标极差较小，随机性对汇总指标影响相对有限（仍不代表模型已充分泛化）。"
    )

    return {
        "per_seed_table": df_seed,
        "overall": overall,
        "raw_per_seed": per_seed,
        "last_seed_full_cv": last_full,
    }


def aggregate_stability_results(stability_out: dict[str, Any]) -> pd.DataFrame:
    """将稳定性结果转为便于写论文的汇总表。"""
    return stability_out["per_seed_table"]


def write_stability_text_report(
    stability_out: dict[str, Any],
    out_path: Path,
    experiment_name: str,
) -> None:
    """生成中文可读稳定性报告（含每 seed 与 overall、波动提示）。"""
    df = stability_out["per_seed_table"]
    ov = stability_out["overall"]
    lines = [
        f"# 稳定性分析报告 — {experiment_name}",
        "",
        "## 设置",
        f"- 随机种子列表: {df['seed'].tolist()}",
        f"- 每种子折数: {ov.get('n_splits_per_seed', '?')}",
        f"- 聚合说明: {ov.get('aggregation_note', '')}",
        "",
        "## 每个随机种子（该种子下 K 折的 mean ± fold 内 std）",
        "",
    ]
    for _, r in df.iterrows():
        lines.append(
            f"- **seed={int(r['seed'])}** | accuracy_mean={r['accuracy_mean']:.4f} (fold_std={r['accuracy_std']:.4f}) | "
            f"f1_macro_mean={r['f1_macro_mean']:.4f} (fold_std={r['f1_macro_std']:.4f})"
        )
    lines.extend(
        [
            "",
            "## 跨种子汇总（对每列 accuracy_mean / f1_macro_mean 再算 mean ± std）",
            "",
            f"- **Accuracy**: {ov['accuracy_overall_mean']:.4f} ± {ov['accuracy_overall_std']:.4f}",
            f"- **F1 macro**: {ov['f1_macro_overall_mean']:.4f} ± {ov['f1_macro_overall_std']:.4f}",
            f"- **Accuracy 极差（max−min）**: {ov['accuracy_range']:.4f}",
            f"- **F1 macro 极差（max−min）**: {ov['f1_macro_range']:.4f}",
            "",
            "## 波动检查",
            "",
            f"- volatility_flag: {ov.get('volatility_flag', False)}",
            f"- {ov.get('volatility_note', '')}",
            "",
        ]
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
