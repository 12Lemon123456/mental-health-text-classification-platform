"""
混淆矩阵绘图（封装 sklearn 混淆矩阵为热图）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import confusion_matrix


def plot_confusion_from_matrix(
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    label_names: list[str],
    out_path: Path,
    title: str = "混淆矩阵",
    dpi: int = 150,
) -> None:
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    cm = confusion_matrix(yt, yp, labels=list(range(len(label_names))))
    plt.figure(figsize=(max(6, len(label_names)), max(5, len(label_names) * 0.45)))
    sns.heatmap(cm, annot=True, fmt="d", cmap="YlOrRd", xticklabels=label_names, yticklabels=label_names)
    plt.xlabel("预测")
    plt.ylabel("真实")
    plt.title(title)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=dpi)
    plt.close()
