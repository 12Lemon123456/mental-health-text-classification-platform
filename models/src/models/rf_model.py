"""
随机森林：与 sklearn RandomForestClassifier 对应。
"""
from __future__ import annotations

from typing import Any

from sklearn.ensemble import RandomForestClassifier


def create_random_forest(**kwargs: Any) -> RandomForestClassifier:
    """创建随机森林分类器。"""
    return RandomForestClassifier(**kwargs)
