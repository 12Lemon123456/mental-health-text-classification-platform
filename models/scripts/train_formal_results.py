#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
正式实验批量训练脚本（用于答辩展示的“预生成结果”）。

目标
----
1) 使用“原始数据集”（本项目中为 mental_illness_classification/data/mental_illness.csv）
2) 批量训练/评估指定模型（以传统模型为主，深度模型为补充展示）
3) 将每个实验结果保存到固定目录，供后端直接读取、前端直接展示

目录规范（固定命名）
-------------------
所有结果均落盘到 psych_text_cls_system/results/formal/<dataset_slug>/<experiment_id>/
目录内保持与现有系统一致的子目录结构：
  - logs/
  - tables/（含 <experiment_id>_summary.csv 等）
  - figures/（含 <experiment_id>_confusion_matrix.png 等）
  - predictions/
  - checkpoints/

注意
----
该脚本尽量做“最小侵入”：不改动 run.py 的主流程，仅生成一份合并后的 YAML 并调用 run.py。
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


@dataclass(frozen=True)
class FormalExperimentSpec:
    """一条正式实验清单项。"""

    experiment_id: str  # 用作 experiment.name 与落盘文件前缀
    feature_type: str  # tfidf / bert
    model_type: str  # nb / rf / rnn / bilstm / bert
    # 可选覆盖项：用于小数据集时减少训练成本/过拟合风险（保持可复现、易答辩）
    overrides: dict[str, Any]


def _workspace_root(cls_root: Path) -> Path:
    """psych_text_cls_system 的父目录即整个工作区根目录。"""

    return cls_root.parent


def _find_raw_dataset(cls_root: Path) -> tuple[Path, str, str]:
    """
    定位“原始数据集”路径与字段结构。

    当前项目约定：
      - mental_illness_classification/data/mental_illness.csv
      - 字段：text / label
    """

    ws = _workspace_root(cls_root)
    p = ws / "mental_illness_classification" / "data" / "mental_illness.csv"
    if not p.is_file():
        raise FileNotFoundError(
            "未找到原始数据集文件：\n"
            f"  期望路径：{p}\n"
            "请确认文件存在，且包含 text、label 两列。"
        )

    # 读取并做最小校验（字段结构确认）
    df = pd.read_csv(p)
    if "text" not in df.columns or "label" not in df.columns:
        raise ValueError(f"原始数据集列不符合要求（需 text,label）：columns={list(df.columns)} path={p}")

    return p.resolve(), "text", "label"


def _dataset_slug_from_path(p: Path) -> str:
    """用于结果目录的稳定命名（避免含空格/中文路径导致前端展示或 URL 解析问题）。"""

    # 固定取 stem（如 mental_illness），足够用于答辩演示
    return p.stem.replace(" ", "_")


def _min_class_count(df: pd.DataFrame, label_col: str) -> int:
    """计算最小类别样本数，用于决定 K 折上限（避免 StratifiedKFold 直接报错）。"""

    vc = df[label_col].astype(str).value_counts()
    return int(vc.min()) if not vc.empty else 0


def _pick_n_splits(df: pd.DataFrame, label_col: str, prefer: int = 5) -> int:
    """
    选择一个尽量“论文友好”的 n_splits，但不超过最小类样本数。
    - 优先 5 折
    - 若数据太小，降到 4/3/2
    """

    m = _min_class_count(df, label_col)
    if m < 2:
        raise ValueError("最小类别样本数 < 2，无法做分层交叉验证（至少要 2 折）。")
    return max(2, min(int(prefer), int(m)))


def _load_merged_template(cls_root: Path, feature_type: str, model_type: str) -> dict[str, Any]:
    """
    加载 configs/ 模板并合并 extends（得到与 run.py 一致的完整配置 dict）。
    这里直接复用 src.utils.config.load_config，避免重复实现合并逻辑。
    """

    sys.path.insert(0, str(cls_root))  # 确保可 import src
    from src.utils.config import load_config  # noqa: WPS433

    tpl_map = {
        ("tfidf", "nb"): "tfidf_nb.yaml",
        ("tfidf", "rf"): "tfidf_rf.yaml",
        ("tfidf", "rnn"): "rnn.yaml",
        ("tfidf", "bilstm"): "bilstm.yaml",
        ("bert", "bert"): "bert.yaml",
    }
    key = (feature_type, model_type)
    if key not in tpl_map:
        raise ValueError(f"不支持的组合：{key}")

    tpl = cls_root / "configs" / tpl_map[key]
    return load_config(tpl)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """递归合并字典：override 优先（用于覆盖少量字段）。"""

    out = dict(base)
    for k, v in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _write_yaml(path: Path, cfg: dict[str, Any]) -> None:
    """落盘 YAML（已合并，无 extends）。"""

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("# 本文件由 scripts/train_formal_results.py 自动生成（已合并模板，无 extends）。\n")
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, default_flow_style=False)


def _run_one(cls_root: Path, yaml_rel: str) -> None:
    """调用 run.py 执行一次实验。"""

    cmd = [sys.executable, str(cls_root / "run.py"), "--config", yaml_rel]
    proc = subprocess.run(cmd, cwd=str(cls_root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        tail = (proc.stderr or "")[-2500:] + "\n---\n" + (proc.stdout or "")[-1500:]
        raise RuntimeError(f"实验失败（exit={proc.returncode}） config={yaml_rel}\n{tail}")


def main() -> None:
    cls_root = Path(__file__).resolve().parent.parent  # psych_text_cls_system/

    # Step 1：识别并确认“原始数据集”路径与字段结构
    raw_path, text_col, label_col = _find_raw_dataset(cls_root)
    df_raw = pd.read_csv(raw_path)
    n_splits = _pick_n_splits(df_raw, label_col, prefer=5)
    dataset_slug = _dataset_slug_from_path(raw_path)

    # 记录一份简要数据画像，便于后端/前端展示“正式实验基于哪个数据”
    meta = {
        "dataset_path": str(raw_path),
        "dataset_slug": dataset_slug,
        "n_samples": int(len(df_raw)),
        "n_classes": int(df_raw[label_col].nunique()),
        "label_counts": df_raw[label_col].astype(str).value_counts().to_dict(),
        "text_col": text_col,
        "label_col": label_col,
        "cv_n_splits": int(n_splits),
    }

    formal_root = cls_root / "results" / "formal" / dataset_slug
    formal_root.mkdir(parents=True, exist_ok=True)
    (formal_root / "dataset_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    # Step 2：设计正式训练实验清单（传统为主，深度为补充展示）
    # 说明：由于数据量可能较小，深度模型的 overrides 会更“保守”，避免答辩现场过拟合/波动太大。
    experiments: list[FormalExperimentSpec] = [
        FormalExperimentSpec(
            experiment_id="tfidf_nb",
            feature_type="tfidf",
            model_type="nb",
            overrides={
                "stability": {"enabled": False},  # 正式结果固定一次 K 折，避免“看起来科学但波动大”
            },
        ),
        FormalExperimentSpec(
            experiment_id="tfidf_rf",
            feature_type="tfidf",
            model_type="rf",
            overrides={
                "stability": {"enabled": False},
            },
        ),
        # 深度模型仅作展示：更小 epoch、更强早停
        FormalExperimentSpec(
            experiment_id="char_rnn",
            feature_type="tfidf",
            model_type="rnn",
            overrides={
                "dl": {
                    "epochs": 6,
                    "early_stopping_patience": 2,
                    "hidden_dim": 64,
                    "dropout": 0.5,
                }
            },
        ),
        FormalExperimentSpec(
            experiment_id="char_bilstm",
            feature_type="tfidf",
            model_type="bilstm",
            overrides={
                "dl": {
                    "epochs": 6,
                    "early_stopping_patience": 2,
                    "hidden_dim": 64,
                    "dropout": 0.5,
                }
            },
        ),
        # BERT：优先冻结 backbone，仅训练分类头（需要配合代码支持）
        FormalExperimentSpec(
            experiment_id="bert_frozen",
            feature_type="bert",
            model_type="bert",
            overrides={
                "bert": {
                    # 启用“冻结特征 + 轻量分类器”方案（更适合小样本展示）
                    "frozen_features": True,
                    "frozen_features_classifier": "logreg",
                    "pooling": "cls",
                    "frozen_features_batch_size": 16,
                }
            },
        ),
    ]

    # Step 3/4：批量训练 + 固定目录规范落盘
    manifest: list[dict[str, Any]] = []
    for spec in experiments:
        result_dir = f"results/formal/{dataset_slug}/{spec.experiment_id}"
        cfg = _load_merged_template(cls_root, spec.feature_type, spec.model_type)

        # 关键覆盖：数据路径、字段、交叉验证、结果目录、实验名（固定）
        cfg = _deep_merge(
            cfg,
            {
                "experiment": {"name": spec.experiment_id, "seed": 42},
                "data": {"path": str(raw_path).replace("\\", "/"), "text_col": text_col, "label_col": label_col},
                "cv": {"n_splits": int(n_splits), "shuffle": True},
                "output": {"results_dir": result_dir, "save_figures": True, "figure_dpi": 150},
            },
        )
        cfg = _deep_merge(cfg, spec.overrides or {})

        out_yaml = cls_root / "runtime_configs" / "formal" / f"{spec.experiment_id}.yaml"
        _write_yaml(out_yaml, cfg)

        yaml_rel = str(out_yaml.resolve().relative_to(cls_root.resolve())).replace("\\", "/")
        print(f"[formal] 开始训练 experiment_id={spec.experiment_id} -> {result_dir}")
        try:
            _run_one(cls_root, yaml_rel)
        except Exception as e:
            # 中文注释：BERT 模型下载/环境问题在离线环境较常见；这里不中断整批实验，
            # 便于至少保证 NB/RF 等传统主实验可用于答辩展示。
            err = str(e)
            print(f"[formal] 失败 experiment_id={spec.experiment_id} err={err[:200]}...")
            manifest.append(
                {
                    "experiment_id": spec.experiment_id,
                    "result_dir": result_dir,
                    "status": "failed",
                    "error": err,
                }
            )
            continue

        print(f"[formal] 完成 experiment_id={spec.experiment_id}")
        manifest.append(
            {
                "experiment_id": spec.experiment_id,
                "result_dir": result_dir,
                "status": "ok",
            }
        )

    (formal_root / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[formal] 全部正式实验已完成。结果目录：{formal_root}")


if __name__ == "__main__":
    main()

