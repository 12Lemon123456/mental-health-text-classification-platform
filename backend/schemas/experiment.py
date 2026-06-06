"""
实验接口的请求/响应 Pydantic 模型。
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RunExperimentRequest(BaseModel):
    """POST /api/run-experiment 请求体。"""

    dataset_name: str = Field(
        ...,
        description="数据文件名或相对 psych_text_cls_system 的相对路径，如 sample_psych_text.csv 或 data/sample/test_data.csv",
    )
    feature_type: str = Field(
        ...,
        description="特征类型：tfidf / bert",
    )
    model_type: str = Field(
        ...,
        description="模型：nb / rf / rnn / bilstm / bert",
    )
    k_fold: int = Field(default=5, ge=2, le=20, description="交叉验证折数")
    seed: int = Field(default=42, description="主随机种子")
    stability_enabled: bool = Field(
        default=False,
        description="是否启用多随机种子稳定性（仅 ML：nb/rf 有效）",
    )
    cv_shuffle: bool = Field(default=True, description="分层划分前是否打乱样本顺序")
    text_col: str | None = Field(
        default=None,
        description="文本列名（与表头一致）；省略则默认 text，并可在数据层自动识别「合并清洗文本」等常见列",
    )
    label_col: str | None = Field(
        default=None,
        description="标签列名；省略则默认 label，并支持「类别」等常见列名自动识别",
    )


class MetricMeanStd(BaseModel):
    """单项指标的均值与标准差（对应 summary.csv 中的 *_mean / *_std）。"""

    mean: float
    std: float


class MetricsPayload(BaseModel):
    """从 summary.csv 解析出的宏平均指标。"""

    accuracy: MetricMeanStd
    precision: MetricMeanStd = Field(..., description="macro precision")
    recall: MetricMeanStd = Field(..., description="macro recall")
    f1: MetricMeanStd = Field(..., description="macro F1")


class RunExperimentResponse(BaseModel):
    """POST /api/run-experiment 成功响应。"""

    success: bool = True
    message: str = "实验完成"
    config_used: str = Field(..., description="本次使用的临时配置文件路径（相对 psych_text_cls_system）")
    metrics: MetricsPayload
    confusion_matrix_path: str = Field(
        ...,
        description="混淆矩阵图片路径（相对 psych_text_cls_system）",
    )
    log_excerpt: str = Field(default="", description="日志文件尾部摘要")
    result_dir: str = Field(
        default="results",
        description="结果根目录相对 psych_text_cls_system 的路径",
    )
    experiment_name: str = Field(..., description="本次实验名，与落盘文件前缀一致")


class ErrorResponse(BaseModel):
    """统一错误结构（也可由 FastAPI HTTPException 返回）。"""

    success: bool = False
    detail: str


class HealthResponse(BaseModel):
    """GET /api/health 响应。"""

    status: str = Field(..., description="ok 表示服务正常且找到实验项目目录")
    cls_root: str = Field(..., description="psych_text_cls_system 根目录（字符串形式）")
    extra: dict[str, Any] = Field(default_factory=dict, description="附加诊断信息")


class FormalExperimentItem(BaseModel):
    """一条可展示的“预生成正式实验”条目。"""

    dataset_slug: str = Field(..., description="数据集标识（用于目录命名）")
    experiment_name: str = Field(..., description="实验名（与 summary/混淆矩阵文件前缀一致）")
    result_dir: str = Field(..., description="结果目录（相对 psych_text_cls_system）")


class FormalExperimentListResponse(BaseModel):
    """GET /api/formal-experiments 响应：正式实验列表。"""

    items: list[FormalExperimentItem] = Field(default_factory=list)


class FormalExperimentResponse(BaseModel):
    """GET /api/formal-experiment 响应：返回一组可直接渲染的结果。"""

    success: bool = True
    message: str = "读取正式实验结果成功"
    experiment_name: str
    result_dir: str
    metrics: MetricsPayload
    confusion_matrix_path: str
    log_excerpt: str = ""


class FinalResultItem(BaseModel):
    """一条“正式训练结果（final_runs）”的列表项。"""

    experiment_name: str
    model_type: str | None = None
    feature_type: str | None = None
    dataset_name: str | None = None
    mode: str = Field(..., description="final / demo / realtime")
    description: str = ""
    # 列表项不强制携带 metrics（避免缺文件导致整表崩溃），但可带一个 ok 标记
    ok: bool = True
    error: str = ""


class FinalResultsResponse(BaseModel):
    """GET /api/final-results 响应：所有正式训练结果列表。"""

    items: list[FinalResultItem] = Field(default_factory=list)


class FinalResultResponse(BaseModel):
    """GET /api/final-result/{name} 响应：单条正式训练结果详情。"""

    success: bool = True
    message: str = "读取正式训练结果成功"
    experiment_name: str
    model_type: str | None = None
    feature_type: str | None = None
    dataset_name: str | None = None
    metrics: MetricsPayload | None = None
    summary_path: str | None = None
    confusion_matrix_path: str | None = None
    log_excerpt: str = ""
    description: str = ""
    mode: str = Field(..., description="final / demo / realtime")
    result_dir: str | None = None
    error: str = ""
