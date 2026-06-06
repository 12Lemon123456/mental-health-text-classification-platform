"""
从 psych_text_cls_system/results 读取本次实验的 summary、混淆矩阵路径、日志摘要。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

from ..schemas.experiment import MetricMeanStd, MetricsPayload
from ..utils.path_utils import get_cls_root


def _read_summary_metrics(tables_dir: Path, experiment_name: str) -> MetricsPayload:
    """读取 {experiment_name}_summary.csv 首行，映射为 MetricsPayload。"""
    csv_path = tables_dir / f"{experiment_name}_summary.csv"
    if not csv_path.is_file():
        raise FileNotFoundError(f"未找到汇总表: {csv_path}")

    df = pd.read_csv(csv_path)
    if df.empty:
        raise ValueError(f"汇总表为空: {csv_path}")

    row = df.iloc[0]

    def pair(prefix: str) -> MetricMeanStd:
        m = float(row[f"{prefix}_mean"])
        s = float(row[f"{prefix}_std"])
        return MetricMeanStd(mean=m, std=s)

    return MetricsPayload(
        accuracy=pair("accuracy"),
        precision=pair("precision_macro"),
        recall=pair("recall_macro"),
        f1=pair("f1_macro"),
    )


def _confusion_matrix_relative(figures_dir: Path, experiment_name: str, cls_root: Path) -> str:
    """返回混淆矩阵文件相对 cls_root 的路径字符串。"""
    p = figures_dir / f"{experiment_name}_confusion_matrix.png"
    if not p.is_file():
        alt = figures_dir / "confusion_matrix.png"
        if alt.is_file():
            p = alt
        else:
            raise FileNotFoundError(f"未找到混淆矩阵图: {experiment_name}_confusion_matrix.png")
    rel = p.resolve().relative_to(cls_root.resolve())
    return str(rel).replace("\\", "/")


def _read_log_excerpt(logs_dir: Path, experiment_name: str, max_chars: int = 4000) -> str:
    """取该实验最近一次日志文件尾部。"""
    if not logs_dir.is_dir():
        return ""
    files = sorted(
        logs_dir.glob(f"{experiment_name}_*.log"),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    if not files:
        return ""
    text = files[0].read_text(encoding="utf-8", errors="replace")
    return text[-max_chars:] if len(text) > max_chars else text


def collect_results(experiment_name: str) -> dict:
    """
    汇总可读结果，供路由层组装 RunExperimentResponse。

    返回 dict，包含 metrics: MetricsPayload, confusion_matrix_path, log_excerpt, result_dir
    """
    cls_root = get_cls_root()
    results_root = cls_root / "results"
    tables_dir = results_root / "tables"
    figures_dir = results_root / "figures"
    logs_dir = results_root / "logs"

    metrics = _read_summary_metrics(tables_dir, experiment_name)
    cm_rel = _confusion_matrix_relative(figures_dir, experiment_name, cls_root)
    log_excerpt = _read_log_excerpt(logs_dir, experiment_name)

    return {
        "metrics": metrics,
        "confusion_matrix_path": cm_rel,
        "log_excerpt": log_excerpt,
        "result_dir": "results",
    }


def collect_results_from_dir(*, experiment_name: str, result_dir: str) -> dict:
    """
    从指定结果目录读取实验结果（用于“预生成正式结果”展示）。

    - result_dir：相对 psych_text_cls_system 的路径，如：
      - results/formal/mental_illness/tfidf_nb

    返回结构与 collect_results 保持一致，便于前端复用同一渲染逻辑。
    """

    cls_root = get_cls_root()
    rel = (result_dir or "").strip().replace("\\", "/")
    if not rel:
        raise ValueError("result_dir 不能为空")
    if ".." in rel or rel.startswith("/"):
        raise ValueError("非法 result_dir")
    if not rel.startswith("results/"):
        raise ValueError("result_dir 必须以 results/ 开头")

    results_root = (cls_root / rel).resolve()
    if not str(results_root).startswith(str(cls_root.resolve())):
        raise ValueError("路径越界")
    if not results_root.is_dir():
        raise FileNotFoundError(f"结果目录不存在: {results_root}")

    tables_dir = results_root / "tables"
    figures_dir = results_root / "figures"
    logs_dir = results_root / "logs"

    metrics = _read_summary_metrics(tables_dir, experiment_name)
    cm_rel = _confusion_matrix_relative(figures_dir, experiment_name, cls_root)
    log_excerpt = _read_log_excerpt(logs_dir, experiment_name)

    return {
        "metrics": metrics,
        "confusion_matrix_path": cm_rel,
        "log_excerpt": log_excerpt,
        "result_dir": rel,
    }


def _safe_read_yaml(path: Path) -> dict:
    """读取 YAML；失败则返回空 dict（避免 final 列表接口崩溃）。"""

    try:
        if not path.is_file():
            return {}
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _infer_mode(experiment_name: str) -> str:
    """根据命名规范推断模式：final / demo / realtime。"""

    n = (experiment_name or "").strip().lower()
    if n.startswith("final_"):
        return "final"
    if n.startswith("demo_"):
        return "demo"
    return "realtime"


def _final_description(experiment_name: str) -> str:
    """答辩友好的固定描述（可按需扩展）。"""

    desc_map = {
        "final_tfidf_nb_original": "主结果模型：TF-IDF + 朴素贝叶斯（原始数据集）。",
        "final_tfidf_rf_original": "主结果模型：TF-IDF + 随机森林（原始数据集）。",
        "final_bert_frozen_original": "补充结果模型：冻结 BERT 特征 + 轻量分类器（更适合小样本展示）。",
        "demo_rnn_original": "展示模型：字符级 RNN（小样本保守配置，结果仅作展示）。",
        "demo_bilstm_original": "展示模型：字符级 BiLSTM（小样本保守配置，结果仅作展示）。",
    }
    return desc_map.get(experiment_name, "")


def _final_runs_root(cls_root: Path) -> Path:
    return cls_root / "results" / "final_runs"


def _final_result_dir(cls_root: Path, name: str) -> tuple[Path, str]:
    """
    将 name 映射到 results/final_runs/<name>，并做安全校验。
    返回 (绝对路径, 相对路径字符串)。
    """

    exp = (name or "").strip()
    if not exp:
        raise ValueError("name 不能为空")
    if "/" in exp or "\\" in exp or ".." in exp:
        raise ValueError("非法 name")
    root = _final_runs_root(cls_root).resolve()
    full = (root / exp).resolve()
    if not str(full).startswith(str(root)):
        raise ValueError("路径越界")
    return full, str(full.relative_to(cls_root.resolve())).replace("\\", "/")


def _read_metrics_payload_from_final_dir(exp_dir: Path, experiment_name: str) -> tuple[MetricsPayload | None, str | None]:
    """
    优先读取实验目录根部的 summary.csv；若不存在，则回退到 tables/<exp>_summary.csv。
    返回 (metrics, summary_path_relative_to_cls_root?) —— summary_path 的相对路径由调用方补齐。
    """

    # 目录根部（批量脚本会复制一份）
    root_summary = exp_dir / "summary.csv"
    if root_summary.is_file():
        df = pd.read_csv(root_summary)
        if not df.empty:
            row = df.iloc[0]
            m = MetricsPayload(
                accuracy=MetricMeanStd(mean=float(row["accuracy_mean"]), std=float(row["accuracy_std"])),
                precision=MetricMeanStd(mean=float(row["precision_macro_mean"]), std=float(row["precision_macro_std"])),
                recall=MetricMeanStd(mean=float(row["recall_macro_mean"]), std=float(row["recall_macro_std"])),
                f1=MetricMeanStd(mean=float(row["f1_macro_mean"]), std=float(row["f1_macro_std"])),
            )
            return m, "summary.csv"

    # 回退：run.py 原生 tables
    tables_dir = exp_dir / "tables"
    try:
        m = _read_summary_metrics(tables_dir, experiment_name)
        return m, f"tables/{experiment_name}_summary.csv"
    except Exception:
        return None, None


def _read_confusion_path_from_final_dir(exp_dir: Path, experiment_name: str) -> str | None:
    """优先取根部 confusion_matrix.png；否则取 figures/<exp>_confusion_matrix.png。"""

    p = exp_dir / "confusion_matrix.png"
    if p.is_file():
        return "confusion_matrix.png"
    fig = exp_dir / "figures"
    if (fig / f"{experiment_name}_confusion_matrix.png").is_file():
        return f"figures/{experiment_name}_confusion_matrix.png"
    if (fig / "confusion_matrix.png").is_file():
        return "figures/confusion_matrix.png"
    return None


def _read_log_excerpt_from_final_dir(exp_dir: Path, experiment_name: str, max_chars: int = 4000) -> str:
    """优先读取根部 log.txt；否则读取 logs/ 下最新实验日志尾部。"""

    root_log = exp_dir / "log.txt"
    if root_log.is_file():
        text = root_log.read_text(encoding="utf-8", errors="replace")
        return text[-max_chars:] if len(text) > max_chars else text
    logs_dir = exp_dir / "logs"
    return _read_log_excerpt(logs_dir, experiment_name, max_chars=max_chars)


def list_final_results() -> list[dict]:
    """
    返回 results/final_runs 下的所有实验列表项。
    - 若某个实验目录不完整，不抛异常，返回 ok=false + error。
    """

    cls_root = get_cls_root()
    root = _final_runs_root(cls_root)
    if not root.is_dir():
        return []

    items: list[dict] = []
    for d in sorted(root.iterdir(), key=lambda p: p.name):
        if not d.is_dir():
            continue
        name = d.name
        cfg = _safe_read_yaml(d / "config_used.yaml")
        model_type = None
        feature_type = None
        dataset_name = None
        try:
            model_type = str((cfg.get("model") or {}).get("name") or "") or None
            feature_type = str((cfg.get("features") or {}).get("type") or "") or None
            dataset_name = Path(str((cfg.get("data") or {}).get("path") or "")).name or None
        except Exception:
            pass

        ok = True
        err = ""
        # 最小完整性检查：summary 或 tables summary 至少存在其一
        if not (d / "summary.csv").is_file() and not (d / "tables" / f"{name}_summary.csv").is_file():
            ok = False
            err = "缺少 summary.csv（或 tables/<exp>_summary.csv）"
        if not (d / "confusion_matrix.png").is_file() and not (d / "figures" / f"{name}_confusion_matrix.png").is_file():
            ok = False
            err = (err + "；" if err else "") + "缺少 confusion_matrix.png"

        items.append(
            {
                "experiment_name": name,
                "model_type": model_type,
                "feature_type": feature_type,
                "dataset_name": dataset_name,
                "mode": _infer_mode(name),
                "description": _final_description(name),
                "ok": ok,
                "error": err,
            }
        )

    return items


def read_final_result(name: str) -> dict:
    """
    读取 results/final_runs/<name> 的详细结果。
    若不完整：不崩溃，返回 success=false + error（尽量带上已存在字段）。
    """

    cls_root = get_cls_root()
    exp_dir, rel_dir = _final_result_dir(cls_root, name)
    if not exp_dir.is_dir():
        return {
            "success": False,
            "message": "结果目录不存在",
            "experiment_name": name,
            "mode": _infer_mode(name),
            "result_dir": None,
            "error": f"结果目录不存在: {exp_dir}",
        }

    cfg = _safe_read_yaml(exp_dir / "config_used.yaml")
    model_type = str((cfg.get("model") or {}).get("name") or "") or None
    feature_type = str((cfg.get("features") or {}).get("type") or "") or None
    dataset_name = Path(str((cfg.get("data") or {}).get("path") or "")).name or None

    metrics, summary_rel_in_dir = _read_metrics_payload_from_final_dir(exp_dir, name)
    cm_rel_in_dir = _read_confusion_path_from_final_dir(exp_dir, name)
    log_excerpt = _read_log_excerpt_from_final_dir(exp_dir, name)

    # 转为相对 cls_root 的路径，供 /api/result-file 使用
    def to_cls_rel(rel_in_dir: str | None) -> str | None:
        if not rel_in_dir:
            return None
        p = (exp_dir / rel_in_dir).resolve()
        try:
            return str(p.relative_to(cls_root.resolve())).replace("\\", "/")
        except Exception:
            return None

    summary_path = to_cls_rel(summary_rel_in_dir)
    cm_path = to_cls_rel(cm_rel_in_dir)

    ok = metrics is not None and summary_path is not None and cm_path is not None
    err = ""
    if metrics is None:
        err = "无法读取 metrics（summary.csv 缺失或格式错误）"
    if summary_path is None:
        err = (err + "；" if err else "") + "summary_path 缺失"
    if cm_path is None:
        err = (err + "；" if err else "") + "confusion_matrix_path 缺失"

    return {
        "success": bool(ok),
        "message": "读取正式训练结果成功" if ok else "结果不完整",
        "experiment_name": name,
        "model_type": model_type,
        "feature_type": feature_type,
        "dataset_name": dataset_name,
        "metrics": metrics,
        "summary_path": summary_path,
        "confusion_matrix_path": cm_path,
        "log_excerpt": log_excerpt,
        "description": _final_description(name),
        "mode": _infer_mode(name),
        "result_dir": rel_dir,
        "error": err,
    }


def read_stability_json_if_exists(experiment_name: str) -> dict | None:
    """若存在 stability_overall.json 则读取（可选扩展）。"""
    cls_root = get_cls_root()
    p = cls_root / "results" / "tables" / f"{experiment_name}_stability_overall.json"
    if not p.is_file():
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)
