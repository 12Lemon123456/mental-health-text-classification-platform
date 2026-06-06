"""
字符级双向 LSTM 文本分类器（PyTorch）。
"""
from __future__ import annotations

import torch
import torch.nn as nn


class CharBiLSTMClassifier(nn.Module):
    """Embedding + BiLSTM + 全连接分类头。"""

    def __init__(
        self,
        vocab_size: int,
        num_classes: int,
        embedding_dim: int = 128,
        hidden_dim: int = 128,
        num_layers: int = 1,
        dropout: float = 0.3,
        pad_idx: int = 0,
    ) -> None:
        super().__init__()
        self.pad_idx = pad_idx
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=pad_idx)
        self.lstm = nn.LSTM(
            embedding_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_dim * 2, num_classes)

    def forward(self, input_ids: torch.Tensor, lengths: torch.Tensor | None = None) -> torch.Tensor:
        emb = self.dropout(self.embedding(input_ids))
        # 训练流程中始终传入 lengths，使用 pack 避免 pad 干扰
        if lengths is None:
            lengths = torch.tensor([input_ids.size(1)] * input_ids.size(0), device=input_ids.device)
        packed = nn.utils.rnn.pack_padded_sequence(
            emb,
            lengths.detach().cpu(),
            batch_first=True,
            enforce_sorted=False,
        )
        _, (h_n, _) = self.lstm(packed)
        forward_last = h_n[-2]
        backward_last = h_n[-1]
        cat = torch.cat([forward_last, backward_last], dim=1)
        logits = self.fc(self.dropout(cat))
        return logits
