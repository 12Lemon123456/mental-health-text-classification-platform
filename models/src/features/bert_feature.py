"""
BERT 特征：封装 HuggingFace tokenizer，用于 Dataset 构建。
也可用于「BERT 向量 + 传统分类器」扩展（本模块提供 encode 方法）。
"""
from __future__ import annotations

from typing import Any

import numpy as np


class BertTokenizerWrapper:
    """加载预训练 tokenizer，对文本列表进行编码。"""

    def __init__(self, model_name: str, max_length: int) -> None:
        from transformers import AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.max_length = max_length

    def encode_batch(self, texts: list[str], padding: bool = True) -> dict[str, list]:
        """返回 transformers 风格的 batch 编码（list 形式，便于 BertTorchDataset）。"""
        enc = self.tokenizer(
            texts,
            padding=padding,
            truncation=True,
            max_length=self.max_length,
            return_tensors=None,
        )
        return {k: v for k, v in enc.items()}

    def encode_numpy_cls_embeddings(
        self,
        texts: list[str],
        model: Any,
        device: Any,
        batch_size: int = 16,
    ) -> np.ndarray:
        """
        提取 [CLS] 向量作为特征（需传入 BertModel 或类似）。
        用于「BERT embedding + 传统分类器」实验扩展。
        """
        import torch

        model.eval()
        out_vecs: list[np.ndarray] = []
        with torch.no_grad():
            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]
                enc = self.tokenizer(
                    batch,
                    padding=True,
                    truncation=True,
                    max_length=self.max_length,
                    return_tensors="pt",
                )
                enc = {k: v.to(device) for k, v in enc.items()}
                hidden = model(**enc).last_hidden_state[:, 0, :]
                out_vecs.append(hidden.cpu().numpy())
        return np.vstack(out_vecs)
