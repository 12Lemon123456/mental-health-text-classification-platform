"""
实验入口：加载配置与数据，按 model.family 分发到 ML / DL / BERT 管线。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

# 项目根目录（psych_text_cls_system/）
ROOT = Path(__file__).resolve().parent.parent


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="心理疾病文本多模型分类对比实验")
    p.add_argument("--config", type=str, required=True, help="YAML 配置文件路径（相对项目根）")
    p.add_argument("--no-figures", action="store_true", help="跳过部分绘图（仍保留混淆矩阵等核心图）")
    return p.parse_args()


def main() -> None:
    from .utils.plot_style import apply_chinese_font

    apply_chinese_font()

    args = _parse_args()
    cfg_path = (ROOT / args.config).resolve()
    if not cfg_path.is_file():
        print(f"错误：找不到配置文件 {cfg_path}", file=sys.stderr)
        sys.exit(1)

    from .utils.config import load_config, ensure_dirs
    from .utils.logger import setup_logger
    from .utils.canonical_outputs import write_canonical_outputs
    from .utils.seed import set_global_seed
    from .utils.io_utils import save_run_metadata
    from .data.loader import load_csv_data
    from .data.preprocess import basic_clean
    from .trainers.train_ml import run_ml_pipeline
    from .trainers.train_dl import run_dl_kfold_cv
    from .trainers.train_bert import run_bert_kfold_cv
    from .evaluation.stability import run_stability_ml, write_stability_text_report
    from .evaluation.confusion_analysis import (
        analyze_confusion_pairs,
        analyze_focus_pairs,
        save_confusion_pair_outputs,
    )
    from .visualization.plot_stability import plot_stability_figures
    from .export.paper_export import export_paper_bundle

    cfg = load_config(cfg_path, configs_dir=cfg_path.parent)
    paths = ensure_dirs(cfg, ROOT)

    exp_name = cfg.get("experiment", {}).get("name", "exp")
    logger, log_file_path = setup_logger(exp_name, paths["logs"])
    base_seed = int(cfg.get("experiment", {}).get("seed", 42))
    _cv_ns = int(cfg.get("cv", {}).get("n_splits", 5))
    _cv_sh = bool(cfg.get("cv", {}).get("shuffle", True))
    _feat_type = str(cfg.get("features", {}).get("type", "?"))
    _model_name = str(cfg.get("model", {}).get("name", "?"))
    _model_family = str(cfg.get("model", {}).get("family", "?"))
    logger.info(
        "[参数联调] run.py 已加载配置 config_path=%s",
        cfg_path,
    )
    logger.info(
        "[参数联调] 配置核心字段 experiment.name=%s experiment.seed=%s cv.n_splits=%s cv.shuffle=%s "
        "features.type=%s model.name=%s model.family=%s",
        exp_name,
        base_seed,
        _cv_ns,
        _cv_sh,
        _feat_type,
        _model_name,
        _model_family,
    )
    set_global_seed(base_seed)

    data_cfg = cfg.get("data", {})
    csv_rel = data_cfg.get("path", "data/sample/test_data.csv")
    data_path = ROOT / csv_rel
    if not data_path.is_file():
        gen_script = ROOT / "scripts" / "gen_test_data.py"
        if gen_script.is_file():
            logger.info("数据文件不存在，正在生成默认测试集: %s", csv_rel)
            subprocess.run([sys.executable, str(gen_script)], check=True)
        if not data_path.is_file():
            print(f"错误：找不到数据文件 {data_path}", file=sys.stderr)
            sys.exit(1)
    _enc = data_cfg.get("encoding")
    if _enc is not None:
        _enc = str(_enc).strip() or None
    df, stats = load_csv_data(
        data_path,
        text_col=data_cfg.get("text_col", "text"),
        label_col=data_cfg.get("label_col", "label"),
        min_text_length=int(data_cfg.get("min_text_length", 1)),
        encoding=_enc,
    )
    logger.info(
        "数据加载完成: n=%s, 类别数=%s, 数据源=%s, 文本列=%s, 标签列=%s",
        stats["n_samples"],
        stats["n_classes"],
        stats.get("data_source", "?"),
        stats.get("text_column_file", "?"),
        stats.get("label_column_file", "?"),
    )
    logger.info("类别分布: %s", json.dumps(stats["label_counts"], ensure_ascii=False))

    df["text"] = df["text"].map(basic_clean)
    le = LabelEncoder()
    y_enc = le.fit_transform(df["label"].values)
    label_names = [str(x) for x in le.classes_]

    save_run_metadata(paths, cfg, extra={"label_names": label_names, "data_stats": stats})

    family = cfg.get("model", {}).get("family", "ml")
    stability_cfg = cfg.get("stability", {})
    stability_on = bool(stability_cfg.get("enabled", False))
    seeds = [int(s) for s in stability_cfg.get("seeds", [42, 52, 62, 72, 82])]

    result_summary: dict[str, Any] | None = None
    stability_df = None

    try:
        if family == "ml":
            if stability_on:
                stab = run_stability_ml(
                    df, y_enc, label_names, cfg, seeds, paths, logger
                )
                stability_df = stab["per_seed_table"]
                stab["per_seed_table"].to_csv(
                    paths["tables"] / f"{exp_name}_stability_per_seed.csv",
                    index=False,
                    encoding="utf-8-sig",
                )
                with open(paths["tables"] / f"{exp_name}_stability_overall.json", "w", encoding="utf-8") as f:
                    json.dump(stab["overall"], f, ensure_ascii=False, indent=2)
                write_stability_text_report(
                    stab,
                    paths["tables"] / f"{exp_name}_stability_report.md",
                    exp_name,
                )
                if cfg.get("output", {}).get("save_figures", True) and not args.no_figures:
                    plot_stability_figures(
                        stability_df,
                        paths["figures"],
                        exp_name,
                        dpi=int(cfg.get("output", {}).get("figure_dpi", 150)),
                    )
                # 最后一个 seed 的 CV 已在循环中完成，仅落盘，不重复训练
                result_summary = stab["last_seed_full_cv"]
                from .trainers.train_ml import save_ml_artifacts

                save_ml_artifacts(df, y_enc, label_names, cfg, paths, result_summary, logger=logger)
            else:
                result_summary = run_ml_pipeline(
                    df, y_enc, label_names, cfg, paths, logger, seed=base_seed
                )

        elif family == "dl":
            result_summary = run_dl_kfold_cv(
                df, y_enc, label_names, cfg, paths, logger, seed=base_seed
            )

        elif family == "bert":
            result_summary = run_bert_kfold_cv(
                df, y_enc, label_names, cfg, paths, logger, seed=base_seed
            )
        else:
            logger.error("未知 model.family: %s", family)
            sys.exit(1)

    except Exception as e:
        logger.exception("实验失败: %s", e)
        raise

    # 易混淆类别分析
    y_true = y_enc.tolist()
    y_pred = result_summary["oof_predictions"]
    pairs_df = analyze_confusion_pairs(y_true, y_pred, label_names, top_k=30)

    focus_cfg = cfg.get("confusion_focus", {})
    focus_pairs_raw = focus_cfg.get(
        "pairs",
        [["抑郁", "精分"], ["抑郁", "抑郁伴焦虑"], ["焦虑", "抑郁伴焦虑"]],
    )
    focus_tuples = [(str(a), str(b)) for a, b in focus_pairs_raw]
    focus_df, focus_msgs = analyze_focus_pairs(y_true, y_pred, label_names, focus_tuples)

    if focus_cfg.get("enabled", True):
        save_confusion_pair_outputs(
            pairs_df,
            focus_df,
            focus_msgs,
            y_true,
            y_pred,
            label_names,
            paths["tables"],
            paths["figures"],
            exp_name,
            dpi=int(cfg.get("output", {}).get("figure_dpi", 150)),
            logger=logger,
        )

    # 论文导出（单实验汇总行）
    if cfg.get("paper_export", {}).get("enabled", True):
        feature_type = "传统TF-IDF" if family == "ml" else ("深度-字符RNN/LSTM" if family == "dl" else "深度-BERT")
        row = {
            "model_name": cfg.get("model", {}).get("name", exp_name),
            "feature_type": feature_type,
            "accuracy_mean": result_summary["accuracy_mean"],
            "accuracy_std": result_summary["accuracy_std"],
            "precision_macro_mean": result_summary["precision_macro_mean"],
            "precision_macro_std": result_summary["precision_macro_std"],
            "recall_macro_mean": result_summary["recall_macro_mean"],
            "recall_macro_std": result_summary["recall_macro_std"],
            "f1_macro_mean": result_summary["f1_macro_mean"],
            "f1_macro_std": result_summary["f1_macro_std"],
        }
        export_paper_bundle(
            cfg,
            paths,
            rows=[row],
            stability_df=stability_df,
            focus_pairs_df=focus_df,
            experiment_name=exp_name,
        )

    write_canonical_outputs(
        paths,
        exp_name,
        stability_df,
        cfg,
        log_file=log_file_path,
    )

    logger.info("实验完成。结果目录: %s", paths["root"])


if __name__ == "__main__":
    main()
