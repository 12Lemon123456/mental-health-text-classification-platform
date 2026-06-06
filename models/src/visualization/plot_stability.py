"""
稳定性可视化：多随机种子下指标折线、箱线、条形图（带误差线）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def plot_stability_figures(
    df_seed: pd.DataFrame,
    out_dir: Path,
    experiment_name: str,
    dpi: int = 150,
) -> None:
    """
    df_seed 列需包含：seed, accuracy_mean, f1_macro_mean（以及可选 *_std）。
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds_num = df_seed["seed"].astype(int).tolist()

    # 折线图（横轴为整数种子，便于阅读）
    plt.figure(figsize=(8, 4))
    plt.plot(seeds_num, df_seed["accuracy_mean"], marker="o", label="Accuracy (mean over folds)")
    plt.plot(seeds_num, df_seed["f1_macro_mean"], marker="s", label="F1 macro (mean over folds)")
    plt.xticks(seeds_num)
    plt.xlabel("Random seed")
    plt.ylabel("Score")
    plt.title(f"不同随机种子下的指标 — {experiment_name}")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_dir / f"{experiment_name}_stability_line.png", dpi=dpi)
    plt.close()

    # 箱线图（把每种子当作一组观测时，此处用 mean 序列近似展示分布）
    plt.figure(figsize=(6, 4))
    data = pd.DataFrame(
        {
            "Accuracy": df_seed["accuracy_mean"].values,
            "F1_macro": df_seed["f1_macro_mean"].values,
        }
    )
    sns.boxplot(data=data)
    plt.title(f"指标分布（跨种子）— {experiment_name}")
    plt.tight_layout()
    plt.savefig(out_dir / f"{experiment_name}_stability_box.png", dpi=dpi)
    plt.close()

    # 条形图 + 误差线（使用 fold std 的均值近似，若无则用 0）
    acc_err = df_seed["accuracy_std"].values if "accuracy_std" in df_seed.columns else np.zeros(len(df_seed))
    f1_err = df_seed["f1_macro_std"].values if "f1_macro_std" in df_seed.columns else np.zeros(len(df_seed))
    x = np.arange(len(seeds_num))
    w = 0.35
    plt.figure(figsize=(max(8, len(seeds_num)), 4))
    plt.bar(x - w / 2, df_seed["accuracy_mean"], width=w, yerr=acc_err, capsize=3, label="Accuracy")
    plt.bar(x + w / 2, df_seed["f1_macro_mean"], width=w, yerr=f1_err, capsize=3, label="F1 macro")
    plt.xticks(x, [str(s) for s in seeds_num])
    plt.xlabel("Seed")
    plt.ylabel("Mean ± std (across folds)")
    plt.title(f"各随机种子下稳定性 — {experiment_name}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{experiment_name}_stability_bar.png", dpi=dpi)
    plt.close()
