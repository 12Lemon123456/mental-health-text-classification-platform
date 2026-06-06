"""
传统机器学习：K 折交叉验证编排（TF-IDF + NB / RF）。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier

from ..data.preprocess import basic_clean
from ..features.tfidf_feature import build_tfidf_vectorizer
from ..evaluation.metrics import compute_metrics_dict, sklearn_report_to_dict
from ..utils.cv_validation import validate_stratified_kfold_splits


def _build_classifier(cfg: dict[str, Any], seed: int):
    name = cfg.get("model", {}).get("name", "multinomial_nb")
    if name == "multinomial_nb":
        alpha = float(cfg.get("ml", {}).get("nb", {}).get("alpha", 1.0))
        return MultinomialNB(alpha=alpha)
    if name == "random_forest":
        rf_cfg = cfg.get("ml", {}).get("rf", {})
        return RandomForestClassifier(
            n_estimators=int(rf_cfg.get("n_estimators", 200)),
            max_depth=rf_cfg.get("max_depth"),
            class_weight=rf_cfg.get("class_weight", "balanced"),
            n_jobs=int(rf_cfg.get("n_jobs", -1)),
            random_state=seed,
        )
    raise ValueError(f"未知 ML 模型: {name}")


def run_ml_cv(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    seed: int,
    paths: dict[str, Path],
    logger: logging.Logger,
) -> dict[str, Any]:
    """
    执行一次分层 K 折交叉验证。
    返回每折指标列表、全量 oof 预测、汇总 mean/std。
    """
    from ..utils.seed import set_global_seed

    set_global_seed(seed)

    texts = [basic_clean(t) for t in df["text"].tolist()]
    n_splits = int(cfg.get("cv", {}).get("n_splits", 5))
    shuffle = bool(cfg.get("cv", {}).get("shuffle", True))
    validate_stratified_kfold_splits(y_encoded, n_splits)

    # sklearn：shuffle=False 时不能传 random_state（会报错且种子本就不生效）
    rs = int(seed) if shuffle else None
    logger.info(
        "[参数联调] ML 交叉验证开始前 n_splits=%s shuffle=%s random_state=%s (传入 StratifiedKFold)",
        n_splits,
        shuffle,
        rs,
    )
    skf = StratifiedKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)
    fold_metrics: list[dict[str, float]] = []
    oof_pred = np.full(len(y_encoded), -1, dtype=int)
    fold_reports: list[str] = []

    model_name = cfg.get("model", {}).get("name", "multinomial_nb")

    for fold, (tr_idx, va_idx) in enumerate(skf.split(np.zeros(len(y_encoded)), y_encoded)):
        vec = build_tfidf_vectorizer(cfg)
        X_tr = vec.fit_transform([texts[i] for i in tr_idx])
        X_va = vec.transform([texts[i] for i in va_idx])
        y_tr = y_encoded[tr_idx]
        y_va = y_encoded[va_idx]

        clf = _build_classifier(cfg, seed)

        # 随机森林不支持稀疏矩阵时需转稠密（注意内存）
        if model_name == "random_forest":
            if sparse.issparse(X_tr):
                X_tr = X_tr.toarray()
            if sparse.issparse(X_va):
                X_va = X_va.toarray()

        clf.fit(X_tr, y_tr)
        y_hat = clf.predict(X_va)
        oof_pred[va_idx] = y_hat

        m = compute_metrics_dict(y_va, y_hat)
        fold_metrics.append(m)
        report = sklearn_report_to_dict(y_va, y_hat, label_names)
        fold_reports.append(f"=== Fold {fold + 1} ===\n{report}")
        logger.info(
            "Fold %d | acc=%.4f f1_macro=%.4f",
            fold + 1,
            m["accuracy"],
            m["f1_macro"],
        )

    # 汇总 mean / std
    summary: dict[str, Any] = {}
    for key in ["accuracy", "precision_macro", "recall_macro", "f1_macro"]:
        vals = [fm[key] for fm in fold_metrics]
        summary[f"{key}_mean"] = float(np.mean(vals))
        summary[f"{key}_std"] = float(np.std(vals))

    summary["fold_metrics"] = fold_metrics
    summary["oof_predictions"] = oof_pred.tolist()
    summary["fold_reports_text"] = "\n\n".join(fold_reports)

    # 全 OOF 上的 classification_report
    valid = oof_pred >= 0
    summary["full_oof_report"] = sklearn_report_to_dict(
        y_encoded[valid], oof_pred[valid], label_names
    )

    return summary
