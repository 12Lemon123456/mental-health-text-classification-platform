"""
分层 K 折（StratifiedKFold）可行性：每类样本数须 ≥ n_splits。
"""
from __future__ import annotations

import numpy as np


def validate_stratified_kfold_splits(y_encoded: np.ndarray, n_splits: int) -> None:
    """
    在构造 StratifiedKFold 之前调用，避免 sklearn 抛出难读的英文 ValueError。

    :raises ValueError: 当 n_splits 大于任一类别的样本数时
    """
    n_splits = int(n_splits)
    if n_splits < 2:
        raise ValueError(f"K 折数 n_splits 须 ≥ 2，当前: {n_splits}")
    counts = np.bincount(np.asarray(y_encoded, dtype=int))
    min_per_class = int(counts.min())
    if n_splits > min_per_class:
        raise ValueError(
            "分层交叉验证要求「每个类别的样本数 ≥ 折数 n_splits」。"
            f"当前 n_splits={n_splits}，各类别中最少样本数为 {min_per_class}。"
            f"请将 K 折数改为不超过 {min_per_class}，或换用每类样本更多的数据集。"
        )
