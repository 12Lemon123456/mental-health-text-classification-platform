"""
模型性能对比柱状图（论文插图）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib.pyplot as plt
import numpy as np


def plot_model_bar_comparison(
    model_names: Sequence[str],
    accuracy: Sequence[float],
    f1: Sequence[float],
    out_path: Path,
    dpi: int = 150,
) -> None:
    """双指标分组柱状图。"""
    x = np.arange(len(model_names))
    w = 0.35
    fig, ax = plt.subplots(figsize=(max(8, len(model_names) * 1.2), 5))
    ax.bar(x - w / 2, accuracy, width=w, label="Accuracy")
    ax.bar(x + w / 2, f1, width=w, label="F1 (macro)")
    ax.set_xticks(x)
    ax.set_xticklabels(model_names, rotation=25, ha="right")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.set_title("模型性能对比")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=dpi)
    plt.close()
