"""
基于 HuggingFace 的 BERT 序列分类封装。
"""
from __future__ import annotations

from typing import Any

import torch.nn as nn


def build_bert_sequence_classifier(
    pretrained_model_name: str,
    num_labels: int,
) -> Any:
    """加载 BertForSequenceClassification。"""
    from transformers import BertForSequenceClassification

    model = BertForSequenceClassification.from_pretrained(
        pretrained_model_name,
        num_labels=num_labels,
    )
    return model
