"""
多项式朴素贝叶斯：与 sklearn MultinomialNB 对应，便于论文中「模块-模型」对应说明。
实际训练逻辑在 evaluation/cv_runner 中直接实例化 MultinomialNB。
"""
from __future__ import annotations

from sklearn.naive_bayes import MultinomialNB


def create_multinomial_nb(alpha: float = 1.0) -> MultinomialNB:
    """创建多项式朴素贝叶斯分类器。"""
    return MultinomialNB(alpha=alpha)
