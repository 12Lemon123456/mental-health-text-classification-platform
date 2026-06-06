"""
TF-IDF 特征：支持 unigram / bigram 与 max_features 等参数。
"""
from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer


def build_tfidf_vectorizer(cfg: dict[str, Any]) -> TfidfVectorizer:
    """根据配置构建 TfidfVectorizer。"""
    tfidf_cfg = cfg.get("features", {}).get("tfidf", {})
    n_min = int(tfidf_cfg.get("ngram_min", 1))
    n_max = int(tfidf_cfg.get("ngram_max", 2))
    max_features = tfidf_cfg.get("max_features", 10000)
    min_df = tfidf_cfg.get("min_df", 1)
    max_df = tfidf_cfg.get("max_df", 1.0)
    sublinear_tf = bool(tfidf_cfg.get("sublinear_tf", False))

    return TfidfVectorizer(
        ngram_range=(n_min, n_max),
        max_features=max_features,
        min_df=min_df,
        max_df=max_df,
        sublinear_tf=sublinear_tf,
    )
