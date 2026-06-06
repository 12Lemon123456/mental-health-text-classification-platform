"""
根据配置构建深度学习模型实例。
"""
from __future__ import annotations

from typing import Any

import torch.nn as nn

from .rnn_model import CharRNNClassifier
from .bilstm_model import CharBiLSTMClassifier
from .bert_model import build_bert_sequence_classifier


def build_dl_classifier(
    name: str,
    vocab_size: int,
    num_classes: int,
    cfg: dict[str, Any],
    pad_idx: int = 0,
) -> nn.Module:
    """构建 RNN 或 BiLSTM 分类模型。"""
    dl = cfg.get("dl", {})
    emb = int(dl.get("embedding_dim", 128))
    hid = int(dl.get("hidden_dim", 128))
    nl = int(dl.get("num_layers", 1))
    drop = float(dl.get("dropout", 0.3))

    if name == "rnn":
        return CharRNNClassifier(
            vocab_size=vocab_size,
            num_classes=num_classes,
            embedding_dim=emb,
            hidden_dim=hid,
            num_layers=nl,
            dropout=drop,
            pad_idx=pad_idx,
        )
    if name == "bilstm":
        return CharBiLSTMClassifier(
            vocab_size=vocab_size,
            num_classes=num_classes,
            embedding_dim=emb,
            hidden_dim=hid,
            num_layers=nl,
            dropout=drop,
            pad_idx=pad_idx,
        )
    raise ValueError(f"未知 DL 模型名: {name}")


def build_bert_model(cfg: dict[str, Any], num_labels: int) -> Any:
    """构建 BERT 分类模型。"""
    name = cfg.get("bert", {}).get("pretrained_model_name", "bert-base-chinese")
    model = build_bert_sequence_classifier(name, num_labels)

    # 中文注释：小数据集正式演示时，优先“冻结 BERT 主体参数”，仅训练分类头以降低过拟合与波动。
    # 该开关由 YAML 配置 bert.freeze_base 控制；默认 False，保持原行为不变。
    freeze = bool(cfg.get("bert", {}).get("freeze_base", False))
    if freeze and hasattr(model, "bert"):
        for p in model.bert.parameters():
            p.requires_grad = False

    return model
