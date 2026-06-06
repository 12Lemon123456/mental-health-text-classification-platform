"""
BERT 微调：K 折交叉验证 + early stopping + 保存每折最佳权重。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.neural_network import MLPClassifier
from torch.utils.data import DataLoader
from tqdm import tqdm
from torch.optim import AdamW
from transformers import get_linear_schedule_with_warmup

from ..data.dataset import BertTorchDataset
from ..data.preprocess import basic_clean
from ..evaluation.metrics import compute_metrics_dict, sklearn_report_to_dict
from ..features.bert_feature import BertTokenizerWrapper
from ..models.factory import build_bert_model
from ..utils.seed import set_global_seed
from ..utils.cv_validation import validate_stratified_kfold_splits


def _evaluate_bert(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray]:
    model.eval()
    ys: list[int] = []
    ps: list[int] = []
    with torch.no_grad():
        for batch in loader:
            labels = batch["labels"].to(device)
            batch = {k: v.to(device) for k, v in batch.items() if k != "labels"}
            out = model(**batch)
            logits = out.logits
            pred = logits.argmax(dim=-1)
            ys.extend(labels.cpu().numpy().tolist())
            ps.extend(pred.cpu().numpy().tolist())
    return np.array(ys), np.array(ps)


def _extract_bert_embeddings(
    *,
    texts: list[str],
    model_name: str,
    max_length: int,
    device: torch.device,
    batch_size: int = 16,
    pooling: str = "cls",
) -> np.ndarray:
    """
    冻结特征方案：使用预训练 BERT 提取文本向量（不做全量微调）。

    - pooling='cls'：取 [CLS] 向量（last_hidden_state[:, 0, :]）
    - pooling='mean'：对 token 维做 mask mean pooling
    """

    from transformers import AutoModel, AutoTokenizer  # 延迟导入，避免无 transformers 时影响其它模型

    tok = AutoTokenizer.from_pretrained(model_name)
    enc = AutoModel.from_pretrained(model_name)
    enc.eval()
    enc.to(device)

    # 中文注释：明确冻结 encoder（不参与梯度更新）
    for p in enc.parameters():
        p.requires_grad = False

    out_vecs: list[np.ndarray] = []
    n = len(texts)
    for i in range(0, n, batch_size):
        batch_texts = texts[i : i + batch_size]
        batch = tok(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        )
        batch = {k: v.to(device) for k, v in batch.items()}
        with torch.no_grad():
            o = enc(**batch)
            last = o.last_hidden_state  # [B, T, H]
            if pooling == "mean":
                mask = batch.get("attention_mask")
                if mask is None:
                    # 兜底：无 mask 时直接均值
                    vec = last.mean(dim=1)
                else:
                    m = mask.unsqueeze(-1).float()  # [B, T, 1]
                    denom = torch.clamp(m.sum(dim=1), min=1.0)
                    vec = (last * m).sum(dim=1) / denom
            else:
                vec = last[:, 0, :]
        out_vecs.append(vec.detach().cpu().numpy())

    return np.concatenate(out_vecs, axis=0) if out_vecs else np.zeros((0, 0), dtype=np.float32)


def _train_light_classifier(
    *,
    classifier_type: str,
    x_train: np.ndarray,
    y_train: np.ndarray,
) -> Any:
    """
    轻量分类器：
    - logreg：Logistic Regression（多分类）
    - linear_svm：Linear SVM（LinearSVC）
    - mlp：小型 MLP（1 层隐藏层）
    """

    ct = (classifier_type or "logreg").strip().lower()
    if ct in ("logreg", "logistic", "logistic_regression"):
        # 中文注释：小样本下增加 max_iter，避免不收敛；类不平衡时可再加 class_weight='balanced'
        return LogisticRegression(max_iter=2000, n_jobs=1)
    if ct in ("linear_svm", "svm", "linearsvc"):
        return LinearSVC()
    if ct in ("mlp", "nn"):
        return MLPClassifier(
            hidden_layer_sizes=(64,),
            activation="relu",
            max_iter=400,
            early_stopping=True,
            n_iter_no_change=10,
        )
    raise ValueError(f"未知 frozen_features_classifier: {classifier_type!r}")


def run_bert_kfold_cv(
    df: pd.DataFrame,
    y_encoded: np.ndarray,
    label_names: list[str],
    cfg: dict[str, Any],
    paths: dict[str, Path],
    logger: logging.Logger,
    seed: int,
) -> dict[str, Any]:
    """BERT 序列分类 K 折交叉验证。"""
    set_global_seed(seed)

    bcfg = cfg.get("bert", {})
    model_name = bcfg.get("pretrained_model_name", "bert-base-chinese")
    max_length = int(bcfg.get("max_length", 128))
    batch_size = int(bcfg.get("batch_size", 8))
    epochs = int(bcfg.get("epochs", 5))
    lr = float(bcfg.get("lr", 2e-5))
    weight_decay = float(bcfg.get("weight_decay", 0.01))
    warmup_ratio = float(bcfg.get("warmup_ratio", 0.1))
    patience = int(bcfg.get("early_stopping_patience", 2))
    num_workers = int(bcfg.get("num_workers", 0))
    # 中文注释：冻结特征 + 轻量分类器（小样本更稳妥、展示更友好）
    frozen_features = bool(bcfg.get("frozen_features", False))
    frozen_clf = str(bcfg.get("frozen_features_classifier", "logreg"))
    pooling = str(bcfg.get("pooling", "cls")).strip().lower()

    texts = [basic_clean(t) for t in df["text"].tolist()]
    n_classes = len(label_names)
    exp_name = cfg.get("experiment", {}).get("name", "bert")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info("BERT 设备: %s", device)

    # ------------------------------------------------------------
    # 冻结特征方案：BERT encoder 提取 embedding + sklearn 轻量分类器
    # ------------------------------------------------------------
    if frozen_features:
        logger.info(
            "BERT 冻结特征模式启用：model=%s pooling=%s classifier=%s",
            model_name,
            pooling,
            frozen_clf,
        )

        n_splits = int(cfg.get("cv", {}).get("n_splits", 5))
        shuffle = bool(cfg.get("cv", {}).get("shuffle", True))
        validate_stratified_kfold_splits(y_encoded, n_splits)
        rs = int(seed) if shuffle else None
        logger.info(
            "[参数联调] Frozen-BERT 交叉验证开始前 n_splits=%s shuffle=%s random_state=%s (传入 StratifiedKFold)",
            n_splits,
            shuffle,
            rs,
        )
        skf = StratifiedKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)

        fold_metrics: list[dict[str, float]] = []
        oof_pred = np.full(len(y_encoded), -1, dtype=int)

        for fold, (tr_idx, va_idx) in enumerate(
            tqdm(skf.split(np.zeros(len(y_encoded)), y_encoded), total=n_splits, desc="FrozenBERT-KFold")
        ):
            tr_texts = [texts[i] for i in tr_idx]
            va_texts = [texts[i] for i in va_idx]
            y_tr = y_encoded[tr_idx]
            y_va = y_encoded[va_idx]

            # 中文注释：每折各自提取 embedding，避免训练集/验证集泄漏
            x_tr = _extract_bert_embeddings(
                texts=tr_texts,
                model_name=model_name,
                max_length=max_length,
                device=device,
                batch_size=max(4, int(bcfg.get("frozen_features_batch_size", 16))),
                pooling=pooling,
            )
            x_va = _extract_bert_embeddings(
                texts=va_texts,
                model_name=model_name,
                max_length=max_length,
                device=device,
                batch_size=max(4, int(bcfg.get("frozen_features_batch_size", 16))),
                pooling=pooling,
            )

            clf = _train_light_classifier(classifier_type=frozen_clf, x_train=x_tr, y_train=y_tr)
            clf.fit(x_tr, y_tr)
            yp = clf.predict(x_va)
            yt = y_va
            m = compute_metrics_dict(yt, yp)
            fold_metrics.append(m)
            oof_pred[va_idx] = yp

            logger.info(
                "  [Frozen-BERT Fold %d/%d] val_acc=%.4f val_f1=%.4f",
                fold + 1,
                n_splits,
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

        logger.info(
            "[参数联调] Frozen-BERT 结果已保存 experiment_name=%s summary.csv=%s",
            exp_name,
            (paths["tables"] / f"{exp_name}_summary.csv").resolve(),
        )
        return summary

    tok_wrap = BertTokenizerWrapper(model_name, max_length)

    n_splits = int(cfg.get("cv", {}).get("n_splits", 5))
    shuffle = bool(cfg.get("cv", {}).get("shuffle", True))
    validate_stratified_kfold_splits(y_encoded, n_splits)
    rs = int(seed) if shuffle else None
    logger.info(
        "[参数联调] BERT 交叉验证开始前 n_splits=%s shuffle=%s random_state=%s (传入 StratifiedKFold)",
        n_splits,
        shuffle,
        rs,
    )
    skf = StratifiedKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)

    fold_metrics: list[dict[str, float]] = []
    oof_pred = np.full(len(y_encoded), -1, dtype=int)

    for fold, (tr_idx, va_idx) in enumerate(
        tqdm(skf.split(np.zeros(len(y_encoded)), y_encoded), total=n_splits, desc="BERT-KFold")
    ):
        tr_texts = [texts[i] for i in tr_idx]
        va_texts = [texts[i] for i in va_idx]
        y_tr = y_encoded[tr_idx]
        y_va = y_encoded[va_idx]

        enc_tr = tok_wrap.encode_batch(tr_texts)
        enc_va = tok_wrap.encode_batch(va_texts)
        train_ds = BertTorchDataset(enc_tr, y_tr)
        val_ds = BertTorchDataset(enc_va, y_va)

        train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=num_workers)
        val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=num_workers)

        model = build_bert_model(cfg, n_classes)
        model = model.to(device)

        num_train_steps = len(train_loader) * epochs
        num_warmup = int(num_train_steps * warmup_ratio)
        opt = AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
        sched = get_linear_schedule_with_warmup(opt, num_warmup, num_train_steps)
        crit = nn.CrossEntropyLoss()

        best_f1 = -1.0
        best_state = None
        bad = 0
        global_step = 0

        for ep in range(1, epochs + 1):
            model.train()
            total_loss = 0.0
            n = 0
            for batch in train_loader:
                labels = batch.pop("labels").to(device)
                batch = {k: v.to(device) for k, v in batch.items()}
                opt.zero_grad()
                out = model(**batch, labels=labels)
                loss = out.loss
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                total_loss += loss.item() * labels.size(0)
                n += labels.size(0)
                global_step += 1
            train_loss = total_loss / max(n, 1)

            yt, yp = _evaluate_bert(model, val_loader, device)
            m = compute_metrics_dict(yt, yp)
            logger.info(
                "  [BERT Fold %d] Epoch %d/%d loss=%.4f val_acc=%.4f val_f1=%.4f",
                fold + 1,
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
                    logger.info("  BERT early stopping epoch %d", ep)
                    break

        if best_state is not None:
            model.load_state_dict({k: v.to(device) for k, v in best_state.items()})

        ckpt_dir = paths["checkpoints"] / exp_name
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        torch.save(best_state, ckpt_dir / f"fold_{fold + 1}_best.pt")

        yt, yp = _evaluate_bert(model, val_loader, device)
        m = compute_metrics_dict(yt, yp)
        fold_metrics.append(m)
        oof_pred[va_idx] = yp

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
    logger.info(
        "[参数联调] 结果已保存 experiment_name=%s summary.csv=%s (混淆矩阵由 main 中易混分析另存)",
        exp_name,
        (paths["tables"] / f"{exp_name}_summary.csv").resolve(),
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
