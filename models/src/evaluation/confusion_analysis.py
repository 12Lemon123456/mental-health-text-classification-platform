"""
易混淆类别对分析：基于混淆矩阵统计误分类次数与比例。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import confusion_matrix

def _ensure_label_index(name: str, label_names: list[str]) -> int | None:
    """名称 -> 索引；不存在则返回 None。"""
    if name in label_names:
        return label_names.index(name)
    return None


def analyze_confusion_pairs(
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    label_names: list[str],
    top_k: int = 20,
) -> pd.DataFrame:
    """
    统计所有「真实类别 i -> 预测类别 j」且 i != j 的误分类对，按次数降序。
    返回 DataFrame：true_name, pred_name, count, proportion_of_errors
    """
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    cm = confusion_matrix(yt, yp, labels=list(range(len(label_names))))
    rows: list[dict[str, Any]] = []
    total_err = int(np.sum(cm) - np.trace(cm))
    if total_err == 0:
        return pd.DataFrame(
            columns=["true_name", "pred_name", "count", "proportion_of_errors"]
        )

    for i in range(len(label_names)):
        for j in range(len(label_names)):
            if i == j:
                continue
            c = int(cm[i, j])
            if c > 0:
                rows.append(
                    {
                        "true_name": label_names[i],
                        "pred_name": label_names[j],
                        "count": c,
                        "proportion_of_errors": c / total_err if total_err else 0.0,
                    }
                )
    df = pd.DataFrame(rows)
    if len(df) == 0:
        return df
    df = df.sort_values("count", ascending=False).head(top_k).reset_index(drop=True)
    return df


def analyze_focus_pairs(
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    label_names: list[str],
    focus_pairs: list[tuple[str, str]],
) -> tuple[pd.DataFrame, list[str]]:
    """
    重点类别对分析：仅统计 (真实类 A, 预测类 B) 的混淆情况。
    若某标签在数据集中不存在，记录提示信息，不抛异常。
    """
    messages: list[str] = []
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    cm = confusion_matrix(yt, yp, labels=list(range(len(label_names))))

    rows: list[dict[str, Any]] = []
    for a, b in focus_pairs:
        ia = _ensure_label_index(a, label_names)
        ib = _ensure_label_index(b, label_names)
        if ia is None:
            messages.append(f"[提示] 标签集中不存在真实类别 {a!r}，已跳过该对。")
            continue
        if ib is None:
            messages.append(f"[提示] 标签集中不存在预测类别 {b!r}，已跳过该对。")
            continue
        # 「真实为 a 却被预测为 b」的次数
        count_ab = int(cm[ia, ib])
        # 在真实为 a 的样本中，被预测为 b 的比例
        support_a = int(cm[ia, :].sum())
        prop_in_true_a = count_ab / support_a if support_a else 0.0
        rows.append(
            {
                "true_name": a,
                "pred_name": b,
                "count_true_to_pred": count_ab,
                "support_true_class": support_a,
                "rate_within_true_class": prop_in_true_a,
            }
        )

    return pd.DataFrame(rows), messages


def save_confusion_pair_outputs(
    df_pairs: pd.DataFrame,
    df_focus: pd.DataFrame,
    messages: list[str],
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    label_names: list[str],
    tables_dir: Path,
    figures_dir: Path,
    experiment_name: str,
    dpi: int = 150,
    *,
    logger: logging.Logger | None = None,
) -> None:
    """保存 CSV、摘要 txt、混淆热图。"""
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    csv_path = tables_dir / f"{experiment_name}_confusion_pairs.csv"
    df_pairs.to_csv(csv_path, index=False, encoding="utf-8-sig")

    focus_path = tables_dir / f"{experiment_name}_focus_pairs.csv"
    df_focus.to_csv(focus_path, index=False, encoding="utf-8-sig")

    txt_path = tables_dir / f"{experiment_name}_confusion_pairs_summary.txt"
    lines = [
        f"实验: {experiment_name}",
        "",
        "=== 误分类对 Top ===",
        df_pairs.to_string(index=False) if len(df_pairs) else "(无)",
        "",
        "=== 重点类别对 ===",
        df_focus.to_string(index=False) if len(df_focus) else "(无)",
        "",
        "=== 提示 ===",
    ]
    lines.extend(messages if messages else ["(无)"])
    txt_path.write_text("\n".join(lines), encoding="utf-8")

    # 混淆矩阵热图
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    cm = confusion_matrix(yt, yp, labels=list(range(len(label_names))))
    plt.figure(figsize=(max(6, len(label_names)), max(5, len(label_names) * 0.5)))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=label_names,
        yticklabels=label_names,
    )
    plt.xlabel("预测")
    plt.ylabel("真实")
    plt.title(f"混淆矩阵 — {experiment_name}")
    plt.tight_layout()
    fig_path = figures_dir / f"{experiment_name}_confusion_matrix.png"
    plt.savefig(fig_path, dpi=dpi)
    plt.close()
    if logger is not None:
        logger.info(
            "[参数联调] 混淆矩阵图已保存 experiment_name=%s confusion_matrix.png=%s",
            experiment_name,
            fig_path.resolve(),
        )
