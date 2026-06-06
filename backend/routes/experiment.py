"""
实验相关路由：健康检查与运行实验。
"""
from __future__ import annotations

import logging
import json

logger = logging.getLogger("backend_api.experiment")

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..schemas.experiment import (
    FinalResultResponse,
    FinalResultsResponse,
    FormalExperimentListResponse,
    FormalExperimentResponse,
    HealthResponse,
    RunExperimentRequest,
    RunExperimentResponse,
)
from ..services.config_builder import build_temp_config, delete_temp_config
from ..services.result_reader import (
    collect_results,
    collect_results_from_dir,
    list_final_results,
    read_final_result,
    read_stability_json_if_exists,
)
from ..services.runner import run_py_subprocess
from ..utils.path_utils import get_cls_root

router = APIRouter(tags=["experiment"])


@router.get("/result-file")
def api_result_file(path: str) -> FileResponse:
    """
    按相对路径返回 psych_text_cls_system 下的结果文件（供前端 <img> 加载混淆矩阵等）。
    仅允许 results/ 前缀，防止路径穿越。
    """
    cls_root = get_cls_root().resolve()
    rel = path.strip().replace("\\", "/")
    if ".." in rel or rel.startswith("/"):
        raise HTTPException(status_code=400, detail="非法路径")
    if not rel.startswith("results/"):
        raise HTTPException(status_code=400, detail="仅允许访问 results/ 下的文件")
    full = (cls_root / rel).resolve()
    if not str(full).startswith(str(cls_root)):
        raise HTTPException(status_code=400, detail="路径越界")
    if not full.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")

    media = "image/png" if full.suffix.lower() == ".png" else "application/octet-stream"
    return FileResponse(full, media_type=media)


@router.get("/health", response_model=HealthResponse)
def api_health() -> HealthResponse:
    """
    健康检查：确认 FastAPI 可用，且 psych_text_cls_system 目录与 run.py 存在。
    """
    cls_root = get_cls_root()
    run_py = cls_root / "run.py"
    ok = cls_root.is_dir() and run_py.is_file()
    return HealthResponse(
        status="ok" if ok else "misconfigured",
        cls_root=str(cls_root),
        extra={"run_py_exists": run_py.is_file()},
    )


@router.post("/run-experiment", response_model=RunExperimentResponse)
def api_run_experiment(body: RunExperimentRequest) -> RunExperimentResponse:
    """
    同步执行一次完整实验；耗时取决于模型与数据量（BERT 可能数分钟至更久）。
    """
    cls_root = get_cls_root()
    if not (cls_root / "run.py").is_file():
        raise HTTPException(status_code=500, detail=f"未找到实验入口 run.py: {cls_root}")

    logger.info(
        "[参数联调] 收到 POST /api/run-experiment 原始 payload JSON: %s",
        json.dumps(body.model_dump(), ensure_ascii=False),
    )

    tmp_yaml: Path | None = None
    try:
        tmp_yaml, exp_name = build_temp_config(
            dataset_name=body.dataset_name,
            feature_type=body.feature_type,
            model_type=body.model_type,
            k_fold=body.k_fold,
            seed=body.seed,
            stability_enabled=body.stability_enabled,
            cv_shuffle=body.cv_shuffle,
            text_col=body.text_col,
            label_col=body.label_col,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    logger.info("[参数联调] 临时配置已生成，YAML 绝对路径: %s", tmp_yaml)

    config_rel = tmp_yaml.resolve().relative_to(cls_root.resolve())
    config_rel_str = str(config_rel).replace("\\", "/")

    proc = run_py_subprocess(config_rel_str, timeout_sec=None)

    if proc.returncode != 0:
        delete_temp_config(tmp_yaml)
        tail = (proc.stderr or "")[-2500:] + "\n---\n" + (proc.stdout or "")[-1500:]
        raise HTTPException(
            status_code=500,
            detail=f"run.py 退出码 {proc.returncode}。输出尾部：\n{tail}",
        )

    try:
        data = collect_results(exp_name)
    except Exception as e:
        delete_temp_config(tmp_yaml)
        raise HTTPException(status_code=500, detail=f"读取实验结果失败: {e}") from e

    delete_temp_config(tmp_yaml)

    # 可选：稳定性 JSON 已落盘，此处不强制返回；如需可扩展响应模型
    _ = read_stability_json_if_exists(exp_name)

    return RunExperimentResponse(
        success=True,
        message="实验完成",
        config_used=config_rel_str,
        metrics=data["metrics"],
        confusion_matrix_path=data["confusion_matrix_path"],
        log_excerpt=data["log_excerpt"],
        result_dir=data["result_dir"],
        experiment_name=exp_name,
    )


@router.get("/formal-experiments", response_model=FormalExperimentListResponse)
def api_formal_experiments() -> FormalExperimentListResponse:
    """
    列出已预生成的“正式实验结果”（不现场训练）。

    扫描目录：
      psych_text_cls_system/results/formal/<dataset_slug>/<experiment_id>/tables/<experiment_id>_summary.csv
    """

    cls_root = get_cls_root()
    formal_root = cls_root / "results" / "formal"
    if not formal_root.is_dir():
        return FormalExperimentListResponse(items=[])

    items = []
    # 仅做最小扫描：以 summary.csv 的存在作为“该实验可展示”的判据
    for summary_csv in formal_root.glob("*/*/tables/*_summary.csv"):
        try:
            # summary_csv: results/formal/<dataset>/<exp>/tables/<exp>_summary.csv
            exp_dir = summary_csv.parent.parent  # .../<exp>
            dataset_slug = exp_dir.parent.name
            exp_name = summary_csv.name.replace("_summary.csv", "")
            rel_dir = exp_dir.resolve().relative_to(cls_root.resolve())
            items.append(
                {
                    "dataset_slug": dataset_slug,
                    "experiment_name": exp_name,
                    "result_dir": str(rel_dir).replace("\\", "/"),
                }
            )
        except Exception:
            continue

    # 排序：同数据集内按 experiment_name 排
    items.sort(key=lambda x: (x["dataset_slug"], x["experiment_name"]))
    return FormalExperimentListResponse(items=items)


@router.get("/formal-experiment", response_model=FormalExperimentResponse)
def api_formal_experiment(result_dir: str, experiment_name: str) -> FormalExperimentResponse:
    """
    读取一个“正式实验结果”，返回给前端直接展示。

    参数：
      - result_dir: 如 results/formal/mental_illness/tfidf_nb
      - experiment_name: 如 tfidf_nb
    """

    try:
        data = collect_results_from_dir(experiment_name=experiment_name, result_dir=result_dir)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    return FormalExperimentResponse(
        success=True,
        message="读取正式实验结果成功",
        experiment_name=experiment_name,
        result_dir=data["result_dir"],
        metrics=data["metrics"],
        confusion_matrix_path=data["confusion_matrix_path"],
        log_excerpt=data["log_excerpt"],
    )


@router.get("/final-results", response_model=FinalResultsResponse)
def api_final_results() -> FinalResultsResponse:
    """
    列出所有“正式训练结果”（来自 psych_text_cls_system/results/final_runs/）。
    - 不依赖现场运行
    - 某条结果不完整时，不崩溃：会在列表项里标记 ok=false + error
    """

    return FinalResultsResponse(items=list_final_results())


@router.get("/final-result/{name}", response_model=FinalResultResponse)
def api_final_result(name: str) -> FinalResultResponse:
    """
    读取指定正式训练结果详情。
    - name 为目录名，例如 final_tfidf_nb_original
    - 若结果不完整：返回 success=false + error（HTTP 仍为 200，避免前端因 404 直接中断展示流程）
    """

    data = read_final_result(name)
    return FinalResultResponse(**data)
