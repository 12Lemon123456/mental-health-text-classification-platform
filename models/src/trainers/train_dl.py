"""
深度学习（RNN / BiLSTM）训练与 K 折交叉验证。
"""
from __future__ import annotations

import logging
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import StratifiedKFold
from torch.utils.data import DataLoader
from tqdm import tqdm

from ..data.dataset import CharIndexDataset
from ..data.preprocess import basic_clean
from ..evaluation.metrics import compute_metrics_dict, sklearn_report_to_dict
from ..utils.cv_validation import validate_stratified_kfold_splits
from ..models.factory import build_dl_classifier
from ..utils.seed import set_global_seed


def _build_char_vocab(texts: list[str], max_vocab: int) -> tuple[dict[str, int], int]:
    """字符级词表：<pad>=0, <unk>=1，其余按频率截断。"""
    counter: Counter[str] = Counter()
    for t in texts:
        for ch in t:
            counter[ch] += 1
    pad_id, unk_id = 0, 1
    most = [p[0] for p in counter.most_common(max(1, max_vocab - 2))]
    char2idx: dict[str, int] = {"<pad>": pad_id, "<unk>": unk_id}
    for ch in most:
        if ch not in char2idx:
            char2idx[ch] = len(char2idx)
        if len(char2idx) >= max_vocab:
            break
    return char2idx, pad_id


def _encode_texts(texts: list[str], char2idx: dict[str, int], max_len: int) -> list[list[int]]:
    unk = char2idx["<unk>"]
    out: list[list[int]] = []
    for t in texts:
        ids = [char2idx.get(ch, unk) for ch in t[:max_len]]
        out.append(ids)
    return out


def _evaluate_model(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray]:
    """返回 y_true, y_pred 数组。"""
    model.eval()
    ys: list[int] = []
    ps: list[int] = []
    with torch.no_grad():
        for batch in loader:
            x = batch["input_ids"].to(device)
            lengths = batch["length"].to(device)
            y = batch["labels"].to(device)
            logits = model(x, lengths)
            pred = logits.argmax(dim=-1)
            ys.extend(y.cpu().numpy().tolist())
            ps.extend(pred.cpu().numpy().tolist())
    return np.array(ys), np.array(ps)


def _train_one_fold(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: torch.device,
    cfg: dict[str, Any],
    paths: dict[str, Path],
    exp_name: str,
    fold_idx: int,
    logger: logging.Logger,
) -> tuple[nn.Module, dict[str, float]]:
    """单折训练，带 early stopping，返回最佳模型与验证集指标。"""
    dl_cfg = cfg.get("dl", {})
    epochs = int(dl_cfg.get("epochs", 30))
    lr = float(dl_cfg.get("lr", 1e-3))
    wd = float(dl_cfg.get("weight_decay", 0.0))
    patience = int(dl_cfg.get("early_stopping_patience", 5))

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=wd)
    crit = nn.CrossEntropyLoss()

    best_f1 = -1.0
    best_state = None
    bad = 0

    for ep in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        n = 0
        for batch in train_loader:
            x = batch["input_ids"].to(device)
            lengths = batch["length"].to(device)
            y = batch["labels"].to(device)
            opt.zero_grad()
            logits = model(x, lengths)
            loss = crit(logits, y)
            loss.backward()
            opt.step()
            total_loss += loss.item() * y.size(0)
            n += y.size(0)
        train_loss = total_loss / max(n, 1)

        yt, yp = _evaluate_model(model, val_loader, device)
        m = compute_metrics_dict(yt, yp)
        logger.info(
            "  [Fold %d] Epoch %d/%d train_loss=%.4f val_acc=%.4f val_f1=%.4f",
            fold_idx + 1,
            ep,
            epochs,
            train_loss,
            m["accuracy"],
            m["f1_macro"],
        )

        if m["f1_macro"] > best_f1:
            best_f1 = m["f1_macro"]
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            bad = 0
        else:
            bad += 1
            if bad >= patience:
                logger.info("  Early stopping at epoch %d", ep)
                break

    if best_state is not None:
        model.load_state_dict(best_state)

    ckpt_dir = paths["checkpoints"] / exp_name
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), ckpt_dir / f"fold_{fold_idx + 1}_best.pt")

    yt, yp = _evaluate_model(model, val_loader, device)
    metrics = compute_metrics_dict(yt, yp)
    return model, metrics


def run_dl_kfold_cv(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    paths: dict[str, Path],
    logger: logging.Logger,
    seed: int,
) -> dict[str, Any]:
    """字符级 RNN/BiLSTM 的 K 折交叉验证。"""
    set_global_seed(seed)

    model_key = cfg.get("model", {}).get("name", "rnn")
    char_cfg = cfg.get("features", {}).get("char", {})
    max_vocab = int(char_cfg.get("max_vocab", 4000))
    max_seq_len = int(char_cfg.get("max_seq_len", 256))
    dl_cfg = cfg.get("dl", {})
    batch_size = int(dl_cfg.get("batch_size", 16))
    num_workers = int(dl_cfg.get("num_workers", 0))

    texts = [basic_clean(t) for t in df["text"].tolist()]
    n_classes = len(label_names)
    exp_name = cfg.get("experiment", {}).get("name", "dl")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info("DL 设备: %s", device)

    n_splits = int(cfg.get("cv", {}).get("n_splits", 5))
    shuffle = bool(cfg.get("cv", {}).get("shuffle", True))
    validate_stratified_kfold_splits(y_encoded, n_splits)
    rs = int(seed) if shuffle else None
    logger.info(
        "[参数联调] DL 交叉验证开始前 n_splits=%s shuffle=%s random_state=%s (传入 StratifiedKFold)",
        n_splits,
        shuffle,
        rs,
    )
    skf = StratifiedKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)

    fold_metrics: list[dict[str, float]] = []
    oof_pred = np.full(len(y_encoded), -1, dtype=int)

    for fold, (tr_idx, va_idx) in enumerate(
        tqdm(skf.split(np.zeros(len(y_encoded)), y_encoded), total=n_splits, desc="DL-KFold")
    ):
        tr_texts = [texts[i] for i in tr_idx]
        char2idx, pad_id = _build_char_vocab(tr_texts, max_vocab)
        vocab_size = len(char2idx)

        tr_seq = _encode_texts([texts[i] for i in tr_idx], char2idx, max_seq_len)
        va_seq = _encode_texts([texts[i] for i in va_idx], char2idx, max_seq_len)
        y_tr = y_encoded[tr_idx]
        y_va = y_encoded[va_idx]

        train_ds = CharIndexDataset(tr_seq, y_tr, max_len=max_seq_len, pad_id=pad_id)
        val_ds = CharIndexDataset(va_seq, y_va, max_len=max_seq_len, pad_id=pad_id)

        train_loader = DataLoader(
            train_ds,
            batch_size=batch_size,
            shuffle=True,
            num_workers=num_workers,
        )
        val_loader = DataLoader(
            val_ds,
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
        )

        model = build_dl_classifier(model_key, vocab_size, n_classes, cfg, pad_idx=pad_id)
        model = model.to(device)

        _, m = _train_one_fold(
            model,
            train_loader,
            val_loader,
            device,
            cfg,
            paths,
            exp_name,
            fold,
            logger,
        )
        fold_metrics.append(m)

        # OOF：验证集预测
        yt, yp = _evaluate_model(model, val_loader, device)
        oof_pred[va_idx] = yp

        logger.info(
            "Fold %d 完成 | acc=%.4f f1=%.4f",
            fold + 1,
            m["accuracy"],
            m["f1_macro"],
        )

    summary: dict[str, Any] = {}
    for key in ["accuracy", "precision_macro", "recall_macro", "f1_macro"]:
        vals = [fm[key] for fm in fold_metrics]
        summary[f"{key}_mean"] = float(np.mean(vals))
        summary[f"{key}_std"] = float(np.std(vals))

    summary["fold_metrics"] = fold_metrics
    summary["oof_predictions"] = oof_pred.tolist()
    valid = oof_pred >= 0
    summary["full_oof_report"] = sklearn_report_to_dict(
        y_encoded[valid], oof_pred[valid], label_names
    )

    # 保存表
    df_folds = pd.DataFrame([{"fold": i + 1, **fm} for i, fm in enumerate(fold_metrics)])
    df_folds.to_csv(paths["tables"] / f"{exp_name}_fold_metrics.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(
        [
            {
                "accuracy_mean": summary["accuracy_mean"],
                "accuracy_std": summary["accuracy_std"],
                "precision_macro_mean": summary["precision_macro_mean"],
                "precision_macro_std": summary["precision_macro_std"],
                "recall_macro_mean": summary["recall_macro_mean"],
                "recall_macro_std": summary["recall_macro_std"],
                "f1_macro_mean": summary["f1_macro_mean"],
                "f1_macro_std": summary["f1_macro_std"],
            }
        ]
    ).to_csv(paths["tables"] / f"{exp_name}_summary.csv", index=False, encoding="utf-8-sig")
    _sum_path = paths["tables"] / f"{exp_name}_summary.csv"
    logger.info(
        "[参数联调] 结果已保存 experiment_name=%s summary.csv=%s (混淆矩阵由 main 中易混分析另存)",
        exp_name,
        _sum_path.resolve(),
    )

    from ..utils.io_utils import save_predictions_csv

    save_predictions_csv(
        y_true=y_encoded.tolist(),
        y_pred=summary["oof_predictions"],
        texts=df["text"].tolist(),
        path=paths["predictions"] / f"{exp_name}_oof_predictions.csv",
        label_names=label_names,
    )
    (paths["tables"] / f"{exp_name}_classification_report.txt").write_text(
        summary["full_oof_report"], encoding="utf-8"
    )

    return summary
