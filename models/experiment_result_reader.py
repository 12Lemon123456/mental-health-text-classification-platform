#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实验结果读取模块：在 run.py 执行完成后，根据 experiment_name 从 results/ 聚合关键产物，
整理为前端可直接序列化的 JSON（缺文件不抛异常，字段为 null 并记入 warnings）。

兼容策略
--------
- summary：优先读取 tables/{experiment_name}_summary.csv；列名兼容 *mean/*std 形式。
- 混淆矩阵：优先 {experiment_name}_confusion_matrix.png；否则在 figures/ 下模糊匹配；
  再否则使用 canonical 的 figures/confusion_matrix.png（若存在）。
- 日志：匹配 logs/{experiment_name}_*.log 中修改时间最新；若无则尝试 logs/latest_run.log。
- OOF 预测：predictions/{experiment_name}_oof_predictions.csv；可选读取 predictions_manifest.csv 做校验。
- 稳定性：若存在 {experiment_name}_stability_overall.json / _stability_per_seed.csv 则一并返回路径或摘要。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# 本模块位于 psych_text_cls_system 根目录
_ROOT = Path(__file__).resolve().parent


def _results_paths(project_root: Path | None = None) -> dict[str, Path]:
    """返回 results 下常用子目录路径。"""
    root = project_root if project_root is not None else _ROOT
    rd = root / "results"
    return {
        "root": rd,
        "tables": rd / "tables",
        "figures": rd / "figures",
        "predictions": rd / "predictions",
        "logs": rd / "logs",
    }


def _format_mean_std(mean: float | None, std: float | None) -> str | None:
    """格式化为论文常用「均值 ± 标准差」字符串。"""
    if mean is None:
        return None
    if std is None:
        return f"{float(mean):.6f}"
    return f"{float(mean):.6f} ± {float(std):.6f}"


def _relative_to_project(path: Path, project_root: Path) -> str:
    """转为相对 project_root 的正斜杠路径。"""
    try:
        return str(path.resolve().relative_to(project_root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def _read_summary_row(tables_dir: Path, experiment_name: str) -> tuple[dict[str, Any] | None, str | None]:
    """
    读取汇总 CSV 首行，解析为 metrics 子结构。
    返回 (metrics_dict, error_hint)；成功时 error_hint 为 None。
    """
    path = tables_dir / f"{experiment_name}_summary.csv"
    if not path.is_file():
        # 兼容：仅按 stem 匹配任意 *_summary.csv（取包含 experiment_name 的）
        candidates = sorted(
            tables_dir.glob("*_summary.csv"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for c in candidates:
            if experiment_name in c.stem:
                path = c
                break
        else:
            return None, f"未找到汇总文件: {experiment_name}_summary.csv"

    try:
        import pandas as pd

        df = pd.read_csv(path)
    except Exception as e:
        return None, f"读取 summary 失败: {e}"

    if df.empty:
        return None, "summary.csv 为空"

    row = df.iloc[0]

    def pick(prefix: str) -> tuple[float | None, float | None]:
        m_key, s_key = f"{prefix}_mean", f"{prefix}_std"
        if m_key not in row.index:
            return None, None
        try:
            m = float(row[m_key])
            s = float(row[s_key]) if s_key in row.index else None
            return m, s
        except (TypeError, ValueError):
            return None, None

    acc_m, acc_s = pick("accuracy")
    p_m, p_s = pick("precision_macro")
    r_m, r_s = pick("recall_macro")
    f_m, f_s = pick("f1_macro")

    metrics = {
        "accuracy": {
            "mean": acc_m,
            "std": acc_s,
            "formatted": _format_mean_std(acc_m, acc_s),
        },
        "precision_macro": {
            "mean": p_m,
            "std": p_s,
            "formatted": _format_mean_std(p_m, p_s),
        },
        "recall_macro": {
            "mean": r_m,
            "std": r_s,
            "formatted": _format_mean_std(r_m, r_s),
        },
        "f1_macro": {
            "mean": f_m,
            "std": f_s,
            "formatted": _format_mean_std(f_m, f_s),
        },
        "source_file": _relative_to_project(path, _ROOT),
    }

    return metrics, None


def _find_confusion_matrix(figures_dir: Path, experiment_name: str, project_root: Path) -> dict[str, Any]:
    """查找混淆矩阵图片路径（多策略，均不存在则返回 null）。"""
    out: dict[str, Any] = {
        "experiment_named": None,
        "canonical": None,
        "matched_by_glob": None,
    }

    primary = figures_dir / f"{experiment_name}_confusion_matrix.png"
    if primary.is_file():
        out["experiment_named"] = _relative_to_project(primary, project_root)

    canonical = figures_dir / "confusion_matrix.png"
    if canonical.is_file():
        out["canonical"] = _relative_to_project(canonical, project_root)

    # 模糊：文件名包含 experiment 片段与 confusion
    if not out["experiment_named"]:
        pat = re.compile(re.escape(experiment_name[: min(20, len(experiment_name))]), re.I)
        for p in figures_dir.glob("*confusion*.png"):
            if pat.search(p.name) or experiment_name in p.name:
                out["matched_by_glob"] = _relative_to_project(p, project_root)
                break

    # 前端优先展示：命名命中 > glob > canonical
    display = out["experiment_named"] or out["matched_by_glob"] or out["canonical"]
    return {
        "paths": out,
        "display_path": display,
        "hint": None if display else "未找到混淆矩阵 PNG，请确认本次实验已保存绘图",
    }


def _read_log_excerpt(logs_dir: Path, experiment_name: str, project_root: Path, max_chars: int = 5000) -> dict[str, Any]:
    """读取与本次实验最相关的日志尾部。"""
    result: dict[str, Any] = {
        "excerpt": None,
        "log_file_used": None,
        "hint": None,
    }
    if not logs_dir.is_dir():
        result["hint"] = "logs 目录不存在"
        return result

    candidates = list(logs_dir.glob(f"{experiment_name}_*.log"))
    if candidates:
        latest = max(candidates, key=lambda p: p.stat().st_mtime)
    else:
        latest = logs_dir / "latest_run.log"
        if not latest.is_file():
            result["hint"] = f"未找到 {experiment_name}_*.log 或 latest_run.log"
            return result

    try:
        text = latest.read_text(encoding="utf-8", errors="replace")
        result["excerpt"] = text[-max_chars:] if len(text) > max_chars else text
        result["log_file_used"] = _relative_to_project(latest, project_root)
    except OSError as e:
        result["hint"] = str(e)

    return result


def _find_prediction_paths(predictions_dir: Path, experiment_name: str, project_root: Path) -> dict[str, Any]:
    """OOF 预测 CSV 与 manifest 中的行（若存在）。"""
    out: dict[str, Any] = {
        "oof_predictions_csv": None,
        "manifest_row": None,
        "manifest_file": None,
    }

    oof = predictions_dir / f"{experiment_name}_oof_predictions.csv"
    if oof.is_file():
        out["oof_predictions_csv"] = _relative_to_project(oof, project_root)

    manifest = predictions_dir / "predictions_manifest.csv"
    if manifest.is_file():
        out["manifest_file"] = _relative_to_project(manifest, project_root)
        try:
            import pandas as pd

            mf = pd.read_csv(manifest)
            if "experiment_id" in mf.columns:
                hit = mf[mf["experiment_id"].astype(str) == experiment_name]
                if not hit.empty:
                    out["manifest_row"] = hit.iloc[0].to_dict()
        except Exception:
            pass

    return out


def _read_stability_artifacts(tables_dir: Path, experiment_name: str, project_root: Path) -> dict[str, Any]:
    """稳定性相关文件（可选）。"""
    st: dict[str, Any] = {
        "enabled": False,
        "overall_json": None,
        "overall_content": None,
        "per_seed_csv": None,
        "hint": None,
    }

    jpath = tables_dir / f"{experiment_name}_stability_overall.json"
    if jpath.is_file():
        st["enabled"] = True
        st["overall_json"] = _relative_to_project(jpath, project_root)
        try:
            st["overall_content"] = json.loads(jpath.read_text(encoding="utf-8"))
        except Exception as e:
            st["hint"] = f"解析 stability_overall.json 失败: {e}"

    pcsv = tables_dir / f"{experiment_name}_stability_per_seed.csv"
    if pcsv.is_file():
        st["enabled"] = True
        st["per_seed_csv"] = _relative_to_project(pcsv, project_root)

    return st


def _fold_metrics_path(tables_dir: Path, experiment_name: str, project_root: Path) -> str | None:
    p = tables_dir / f"{experiment_name}_fold_metrics.csv"
    if p.is_file():
        return _relative_to_project(p, project_root)
    return None


def read_experiment_bundle(
    experiment_name: str,
    *,
    project_root: Path | None = None,
    log_tail_chars: int = 5000,
) -> dict[str, Any]:
    """
    读取单次实验的可展示结果，返回统一 JSON 结构（全部为可 json.dumps 的类型）。

    :param experiment_name: 与 configs 中 experiment.name 一致，亦为落盘文件前缀
    :param project_root: 默认本仓库 psych_text_cls_system 根目录
    :param log_tail_chars: 日志摘要最大字符数
    """
    project_root = project_root if project_root is not None else _ROOT
    paths = _results_paths(project_root)
    warnings: list[str] = []

    bundle: dict[str, Any] = {
        "success": True,
        "experiment_name": experiment_name,
        "result_dir": "results",
        "result_dir_absolute_hint": str(paths["root"].resolve()),
        "metrics": None,
        "cv": {
            "fold_metrics_path": _fold_metrics_path(paths["tables"], experiment_name, project_root),
            "note": "K 折明细见 fold_metrics；汇总 mean/std 见 metrics",
        },
        "stability": _read_stability_artifacts(paths["tables"], experiment_name, project_root),
        "confusion_matrix": _find_confusion_matrix(paths["figures"], experiment_name, project_root),
        "predictions": _find_prediction_paths(paths["predictions"], experiment_name, project_root),
        "logs": _read_log_excerpt(paths["logs"], experiment_name, project_root, max_chars=log_tail_chars),
        "warnings": warnings,
    }

    metrics, err = _read_summary_row(paths["tables"], experiment_name)
    bundle["metrics"] = metrics
    if err:
        warnings.append(err)

    if bundle["metrics"] is None:
        bundle["success"] = False
        warnings.append("核心指标 summary 不可用，请检查实验是否完整运行")

    return bundle


def bundle_to_json_str(bundle: dict[str, Any], *, indent: int = 2) -> str:
    """序列化为 JSON 字符串（供 HTTP 响应或写文件）。"""
    return json.dumps(bundle, ensure_ascii=False, indent=indent, default=str)


# ---------------------------------------------------------------------------
# 可选：供 run.py 在实验成功后写入「侧车」JSON（最小侵入，见 README 建议）
# ---------------------------------------------------------------------------


def write_last_bundle_sidecar(bundle: dict[str, Any], project_root: Path | None = None) -> Path | None:
    """
    将 bundle 写入 results/tables/last_experiment_bundle.json，便于外部只看固定文件名。
    若不需要固定文件名，可不调用此函数。
    """
    try:
        project_root = project_root if project_root is not None else _ROOT
        out = project_root / "results" / "tables" / "last_experiment_bundle.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(bundle_to_json_str(bundle), encoding="utf-8")
        return out
    except OSError:
        return None
