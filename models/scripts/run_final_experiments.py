#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量运行“最终论文/答辩”正式实验，并将结果保存为固定、可复用目录。

为什么需要本脚本？
--------------
- 前端/后端都希望直接读取“预生成的正式结果”，避免答辩现场长时间训练与不稳定波动。
- 现有 run.py 已能生成 tables/figures/logs 等产物；本脚本负责：
  1) 按清单批量运行
  2) 失败不中断
  3) 显示总进度、当前实验状态，并尽量从日志中解析 epoch 进度
  4) 将关键产物额外汇总到实验目录根部（metrics.json / summary.csv / confusion_matrix.png / log.txt / config_used.yaml）

结果目录规范（固定命名）
----------------------
psych_text_cls_system/results/final_runs/<experiment_name>/
  - config_used.yaml
  - metrics.json
  - summary.csv
  - confusion_matrix.png
  - log.txt
  - (run.py 原生子目录) logs/ tables/ figures/ predictions/ checkpoints/

实验清单（原始数据集）
--------------------
- final_tfidf_nb_original
- final_tfidf_rf_original
- final_bert_frozen_original
- demo_rnn_original
- demo_bilstm_original
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from tqdm import tqdm


# ----------------------------
# 基础配置：原始数据集定位
# ----------------------------


def _cls_root() -> Path:
    """psych_text_cls_system 根目录。"""

    return Path(__file__).resolve().parent.parent


def _workspace_root(cls_root: Path) -> Path:
    """整个工作区根目录（psych_text_cls_system 的父目录）。"""

    return cls_root.parent


def find_original_dataset(cls_root: Path) -> tuple[Path, str, str]:
    """
    定位“原始数据集”路径与字段结构。

    约定：
      - mental_illness_classification/data/mental_illness.csv
      - 列：text / label
    """

    ws = _workspace_root(cls_root)
    p = ws / "mental_illness_classification" / "data" / "mental_illness.csv"
    if not p.is_file():
        raise FileNotFoundError(
            "未找到原始数据集文件：\n"
            f"  期望路径：{p}\n"
            "请将原始数据放置到该位置（或按需修改本脚本的 find_original_dataset）。"
        )
    # 最小校验：列存在
    df = pd.read_csv(p)
    if "text" not in df.columns or "label" not in df.columns:
        raise ValueError(f"原始数据集需包含 text,label 两列，当前列：{list(df.columns)} path={p}")
    return p.resolve(), "text", "label"


def pick_n_splits(df: pd.DataFrame, label_col: str, prefer: int = 5) -> int:
    """
    为小样本数据选择一个“可跑且更稳”的 K 折数。
    - 优先 5 折
    - 不超过最小类别样本数（否则 StratifiedKFold 会直接报错）
    """

    vc = df[label_col].astype(str).value_counts()
    if vc.empty:
        raise ValueError("数据为空，无法训练")
    m = int(vc.min())
    if m < 2:
        raise ValueError("最小类别样本数 < 2，无法做分层交叉验证（至少 2 折）。")
    return max(2, min(int(prefer), int(m)))


# ----------------------------
# 实验清单定义
# ----------------------------


@dataclass(frozen=True)
class ExperimentSpec:
    """最终实验清单项。"""

    name: str  # 固定 experiment.name，也是最终目录名
    feature_type: str  # tfidf / bert
    model_type: str  # nb / rf / rnn / bilstm / bert
    role: str  # 主结果 / 补充结果 / 展示
    overrides: dict[str, Any]


FINAL_EXPERIMENTS: list[ExperimentSpec] = [
    # A. 主结果模型（论文主表格）
    ExperimentSpec(
        name="final_tfidf_nb_original",
        feature_type="tfidf",
        model_type="nb",
        role="主结果（论文主表格）",
        overrides={
            # 中文注释：正式“最终结果”建议固定一次 K 折即可，避免多种子带来解释成本与波动。
            "stability": {"enabled": False},
        },
    ),
    ExperimentSpec(
        name="final_tfidf_rf_original",
        feature_type="tfidf",
        model_type="rf",
        role="主结果（论文主表格）",
        overrides={
            "stability": {"enabled": False},
        },
    ),
    # B. 补充结果模型：BERT 冻结主干 + 轻量分类头
    ExperimentSpec(
        name="final_bert_frozen_original",
        feature_type="bert",
        model_type="bert",
        role="补充结果（探索性）",
        overrides={
            "bert": {
                # 中文注释：冻结 BERT 主干，仅训练分类头，降低小样本过拟合与波动。
                # 这里启用“冻结特征 + 轻量分类器”方案（非全量微调）
                "frozen_features": True,
                "frozen_features_classifier": "logreg",  # logreg / linear_svm / mlp
                "pooling": "cls",
                "frozen_features_batch_size": 16,
            }
        },
    ),
    # C. 展示模型：RNN / BiLSTM（小样本保守配置）
    ExperimentSpec(
        name="demo_rnn_original",
        feature_type="tfidf",
        model_type="rnn",
        role="展示模型",
        overrides={
            "dl": {
                "epochs": 6,
                "early_stopping_patience": 2,
                "hidden_dim": 64,
                "dropout": 0.5,
            }
        },
    ),
    ExperimentSpec(
        name="demo_bilstm_original",
        feature_type="tfidf",
        model_type="bilstm",
        role="展示模型",
        overrides={
            "dl": {
                "epochs": 6,
                "early_stopping_patience": 2,
                "hidden_dim": 64,
                "dropout": 0.5,
            }
        },
    ),
]


# ----------------------------
# 配置生成：最小侵入复用模板
# ----------------------------


def load_merged_template(cls_root: Path, feature_type: str, model_type: str) -> dict[str, Any]:
    """
    加载 configs/ 模板并合并 extends（得到完整配置 dict）。
    复用 src.utils.config.load_config，保证与现有 run.py 行为一致。
    """

    sys.path.insert(0, str(cls_root))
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


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """递归合并字典：override 优先。"""

    out = dict(base)
    for k, v in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def write_yaml(path: Path, cfg: dict[str, Any]) -> None:
    """写入 YAML（已合并，无 extends），供 run.py --config 使用。"""

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("# 本文件由 scripts/run_final_experiments.py 自动生成（已合并模板，无 extends）。\n")
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, default_flow_style=False)


# ----------------------------
# 运行与产物整理
# ----------------------------


_EPOCH_RE = re.compile(r"Epoch\\s+(\\d+)/(\\d+)", re.IGNORECASE)


def _latest_log_file(logs_dir: Path, exp_name: str) -> Path | None:
    """取该实验最新的日志文件（按 mtime）。"""

    if not logs_dir.is_dir():
        return None
    files = sorted(logs_dir.glob(f"{exp_name}_*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def run_experiment_subprocess(
    *,
    cls_root: Path,
    config_rel: str,
    exp_name: str,
    overall_bar: tqdm,
) -> tuple[int, str]:
    """
    子进程运行 run.py，并实时读取 stdout/stderr。
    返回 (exit_code, combined_output_tail)。
    """

    cmd = [sys.executable, str(cls_root / "run.py"), "--config", config_rel]
    proc = subprocess.Popen(  # noqa: S603
        cmd,
        cwd=str(cls_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    tail_lines: list[str] = []
    epoch_hint = ""

    assert proc.stdout is not None
    for line in proc.stdout:
        # 控制台尽量不刷屏：只截取尾部用于失败诊断
        tail_lines.append(line.rstrip("\n"))
        if len(tail_lines) > 200:
            tail_lines = tail_lines[-200:]

        m = _EPOCH_RE.search(line)
        if m:
            epoch_hint = f"epoch={m.group(1)}/{m.group(2)}"
        if epoch_hint:
            overall_bar.set_postfix_str(f"{exp_name} | 运行中 | {epoch_hint}", refresh=False)

    code = proc.wait()
    tail = "\n".join(tail_lines[-200:])
    return int(code), tail


def write_metrics_json_from_summary(summary_csv: Path, out_json: Path) -> dict[str, Any]:
    """从 summary.csv 提取关键指标，写入 metrics.json。"""

    df = pd.read_csv(summary_csv)
    if df.empty:
        raise ValueError(f"summary.csv 为空：{summary_csv}")
    row = df.iloc[0].to_dict()

    def get_pair(prefix: str) -> dict[str, float]:
        return {
            "mean": float(row.get(f"{prefix}_mean", 0.0)),
            "std": float(row.get(f"{prefix}_std", 0.0)),
        }

    metrics = {
        "accuracy": get_pair("accuracy"),
        "precision_macro": get_pair("precision_macro"),
        "recall_macro": get_pair("recall_macro"),
        "f1_macro": get_pair("f1_macro"),
    }
    out_json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def collect_and_materialize_artifacts(
    *,
    exp_root: Path,
    exp_name: str,
    config_used_yaml: Path,
) -> dict[str, Any]:
    """
    将关键产物“复制/汇总”到实验目录根部，便于后端/前端统一读取。
    返回一个 dict，用于最终汇总报告。
    """

    # 1) config_used.yaml
    shutil.copyfile(config_used_yaml, exp_root / "config_used.yaml")

    # 2) summary.csv（优先 tables/<exp>_summary.csv）
    tables_dir = exp_root / "tables"
    summary_src = tables_dir / f"{exp_name}_summary.csv"
    if not summary_src.is_file():
        raise FileNotFoundError(f"未找到 summary.csv：{summary_src}")
    shutil.copyfile(summary_src, exp_root / "summary.csv")

    # 3) metrics.json（从 summary.csv 生成）
    metrics = write_metrics_json_from_summary(summary_src, exp_root / "metrics.json")

    # 4) confusion_matrix.png（复制 figures/<exp>_confusion_matrix.png）
    figures_dir = exp_root / "figures"
    cm_src = figures_dir / f"{exp_name}_confusion_matrix.png"
    if not cm_src.is_file():
        # 兜底：部分流程也会生成 figures/confusion_matrix.png
        alt = figures_dir / "confusion_matrix.png"
        if alt.is_file():
            cm_src = alt
        else:
            raise FileNotFoundError(f"未找到混淆矩阵图片：{cm_src}")
    shutil.copyfile(cm_src, exp_root / "confusion_matrix.png")

    # 5) log.txt（取 logs 下最新日志；若不存在，则写空）
    logs_dir = exp_root / "logs"
    latest = _latest_log_file(logs_dir, exp_name)
    if latest and latest.is_file():
        # 中文注释：答辩展示更希望“一眼能看完”，这里保存完整日志；必要时可改为截断尾部。
        shutil.copyfile(latest, exp_root / "log.txt")
        log_path = str(latest.name)
    else:
        (exp_root / "log.txt").write_text("", encoding="utf-8")
        log_path = ""

    return {
        "summary_csv": str((Path("tables") / summary_src.name).as_posix()),
        "metrics": metrics,
        "confusion_matrix": str((Path("figures") / cm_src.name).as_posix()),
        "log_file": log_path,
    }


def main() -> None:
    cls_root = _cls_root()
    raw_path, text_col, label_col = find_original_dataset(cls_root)
    df_raw = pd.read_csv(raw_path)
    n_splits = pick_n_splits(df_raw, label_col, prefer=5)

    out_root = cls_root / "results" / "final_runs"
    out_root.mkdir(parents=True, exist_ok=True)

    # 汇总报告（训练完成后写入）
    report: dict[str, Any] = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "dataset": {
            "path": str(raw_path),
            "n_samples": int(len(df_raw)),
            "n_classes": int(df_raw[label_col].nunique()),
            "label_counts": df_raw[label_col].astype(str).value_counts().to_dict(),
            "text_col": text_col,
            "label_col": label_col,
            "cv_n_splits": int(n_splits),
        },
        "experiments": [],
        "ok": 0,
        "failed": 0,
    }

    overall = tqdm(FINAL_EXPERIMENTS, desc="总进度", unit="exp")

    for spec in overall:
        exp_name = spec.name
        exp_root = out_root / exp_name
        status = {"name": exp_name, "role": spec.role, "status": "准备中"}
        report["experiments"].append(status)

        # 结果目录结构：确保与 run.py 兼容
        exp_root.mkdir(parents=True, exist_ok=True)

        overall.set_postfix_str(f"{exp_name} | 准备中", refresh=False)

        # 生成 config_used.yaml（已合并模板，无 extends）
        cfg = load_merged_template(cls_root, spec.feature_type, spec.model_type)
        cfg = deep_merge(
            cfg,
            {
                "experiment": {"name": exp_name, "seed": 42},
                "data": {"path": str(raw_path).replace("\\", "/"), "text_col": text_col, "label_col": label_col},
                "cv": {"n_splits": int(n_splits), "shuffle": True},
                "output": {
                    "results_dir": f"results/final_runs/{exp_name}",
                    "save_figures": True,
                    "figure_dpi": 150,
                },
            },
        )
        cfg = deep_merge(cfg, spec.overrides or {})

        cfg_path = cls_root / "runtime_configs" / "final_runs" / f"{exp_name}.yaml"
        write_yaml(cfg_path, cfg)

        # 保存一份 config_used.yaml 到实验目录根部（即使训练失败也保留，便于排查）
        shutil.copyfile(cfg_path, exp_root / "config_used.yaml")

        # 运行实验（失败不中断）
        status["status"] = "运行中"
        overall.set_postfix_str(f"{exp_name} | 运行中", refresh=False)

        config_rel = str(cfg_path.resolve().relative_to(cls_root.resolve())).replace("\\", "/")
        try:
            code, tail = run_experiment_subprocess(
                cls_root=cls_root,
                config_rel=config_rel,
                exp_name=exp_name,
                overall_bar=overall,
            )
            if code != 0:
                raise RuntimeError(f"run.py exit={code}\n{tail}")

            # 关键产物整理：metrics.json / summary.csv / confusion_matrix.png / log.txt / config_used.yaml
            artifacts = collect_and_materialize_artifacts(
                exp_root=exp_root,
                exp_name=exp_name,
                config_used_yaml=cfg_path,
            )
            status.update({"status": "完成", "artifacts": artifacts})
            report["ok"] += 1
            overall.set_postfix_str(f"{exp_name} | 完成", refresh=False)

        except Exception as e:
            status.update({"status": "失败", "error": str(e)})
            report["failed"] += 1
            overall.set_postfix_str(f"{exp_name} | 失败", refresh=False)

    # 输出汇总报告
    report_path = out_root / "_final_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要（答辩友好）
    ok = report["ok"]
    failed = report["failed"]
    print("\n=== 最终实验批量运行完成 ===")
    print(f"数据集: {raw_path}")
    print(f"CV: n_splits={n_splits} | n_samples={len(df_raw)} | n_classes={df_raw[label_col].nunique()}")
    print(f"成功: {ok} | 失败: {failed}")
    print(f"结果根目录: {out_root}")
    print(f"汇总报告: {report_path}")


if __name__ == "__main__":
    main()

