"""
字符级 RNN 文本分类器（PyTorch）。
"""
from __future__ import annotations

import torch
import torch.nn as nn


class CharRNNClassifier(nn.Module):
    """Embedding + GRU（作为 RNN 实现）+ 全连接分类头。"""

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
        self.rnn = nn.GRU(
            embedding_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_dim, num_classes)

    def forward(self, input_ids: torch.Tensor, lengths: torch.Tensor | None = None) -> torch.Tensor:
        emb = self.dropout(self.embedding(input_ids))
        if lengths is None:
            lengths = torch.tensor([input_ids.size(1)] * input_ids.size(0), device=input_ids.device)
        packed = nn.utils.rnn.pack_padded_sequence(
            emb,
            lengths.detach().cpu(),
            batch_first=True,
            enforce_sorted=False,
        )
        _, h = self.rnn(packed)
        last = h[-1]
        logits = self.fc(self.dropout(last))
        return logits
