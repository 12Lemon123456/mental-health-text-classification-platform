#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实验参数 → 临时 YAML 配置文件（runtime_configs/）

设计说明
--------
1. 不直接修改 configs/ 下固定模板，而是：
   - 用 src.utils.config.load_config 加载「已有模板链」（含 extends 合并），得到完整 dict；
   - 在内存中覆盖 data / cv / experiment / stability 等字段；
   - 将「已合并后的完整配置」写入 runtime_configs/xxx.yaml（文件中不再写 extends）。

2. 为何不能简单在 runtime_configs 里写 extends: ../configs/xxx.yaml？
   load_config 递归加载父配置时，若子文件在 runtime_configs/，传入的 configs_dir 会导致
   父模板内部的 extends: base 解析到错误路径。故采用「先合并再落盘」避免改动 load_config。

3. 前端字段与 psych_text_cls_system 配置的对应关系（见文末「参数映射表」）。
"""
from __future__ import annotations

import copy
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

# 本文件位于 psych_text_cls_system/ 根目录，与 run.py 同级
_ROOT = Path(__file__).resolve().parent

_LOG = logging.getLogger("psych_text_cls.runtime_config")

# 将项目根加入 sys.path，便于从命令行或外部包导入时加载 src
import sys

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.utils.config import load_config  # noqa: E402

# ---------------------------------------------------------------------------
# 合法取值（与前端、backend_api 约定一致）
# ---------------------------------------------------------------------------

VALID_FEATURE_TYPES = frozenset({"tfidf", "bert"})
VALID_MODEL_TYPES = frozenset({"nb", "rf", "rnn", "bilstm", "bert"})

# (feature_type, model_type) -> configs/ 下的模板文件名（通过 extends 链已能表达特征与模型）
_TEMPLATE_FILE: dict[tuple[str, str], str] = {
    ("tfidf", "nb"): "tfidf_nb.yaml",
    ("tfidf", "rf"): "tfidf_rf.yaml",
    ("tfidf", "rnn"): "rnn.yaml",
    ("tfidf", "bilstm"): "bilstm.yaml",
    ("bert", "bert"): "bert.yaml",
}


@dataclass
class RuntimeExperimentParams:
    """运行实验所需的运行时参数（与 FastAPI / 前端字段对齐）。"""

    dataset_name: str
    feature_type: str  # tfidf | bert
    model_type: str  # nb | rf | rnn | bilstm | bert
    k_fold: int
    seed: int
    stability_enabled: bool = False
    cv_shuffle: bool = True
    text_col: str | None = None
    label_col: str | None = None


def _validate_params(p: RuntimeExperimentParams) -> None:
    """基础校验：非法组合直接抛 ValueError。"""
    ft = p.feature_type.lower().strip()
    mt = p.model_type.lower().strip()
    if ft not in VALID_FEATURE_TYPES:
        raise ValueError(f"feature_type 非法，应为 {sorted(VALID_FEATURE_TYPES)}，当前: {p.feature_type}")
    if mt not in VALID_MODEL_TYPES:
        raise ValueError(f"model_type 非法，应为 {sorted(VALID_MODEL_TYPES)}，当前: {p.model_type}")
    if ft == "bert" and mt != "bert":
        raise ValueError("feature_type 为 bert 时，model_type 必须为 bert")
    if mt == "bert" and ft != "bert":
        raise ValueError("model_type 为 bert 时，feature_type 必须为 bert")
    key = (ft, mt)
    if key not in _TEMPLATE_FILE:
        raise ValueError(f"不支持的组合 (feature_type={ft}, model_type={mt})")

    if p.k_fold <= 1:
        raise ValueError(f"k_fold 必须大于 1（建议 >=2），当前: {p.k_fold}")
    if p.k_fold > 20:
        raise ValueError(f"k_fold 过大（>20），当前: {p.k_fold}")

    is_ml = mt in ("nb", "rf")
    if p.stability_enabled and not is_ml:
        raise ValueError("stability_enabled 仅支持 model_type 为 nb 或 rf（与现有 ML 稳定性管线一致）")


def _resolve_dataset_path_relative(dataset_name: str) -> str:
    """
    将 dataset_name 解析为写入 YAML 的 data.path（相对 psych_text_cls_system 根目录）。
    查找顺序：相对路径原样、data/sample/<文件名>、data/<文件名>。
    """
    raw = (dataset_name or "").strip()
    if not raw:
        raise ValueError("dataset_name 不能为空")

    p = Path(raw)
    if p.is_absolute():
        if not p.is_file():
            raise ValueError(f"找不到数据文件: {p}")
        return str(p).replace("\\", "/")

    candidates = [
        _ROOT / raw,
        _ROOT / "data" / "sample" / raw,
        _ROOT / "data" / raw,
    ]
    for c in candidates:
        if c.is_file():
            rel = c.resolve().relative_to(_ROOT.resolve())
            return str(rel).replace("\\", "/")

    raise ValueError(
        f"找不到数据文件: {raw}。请放入 data/sample/ 或提供相对项目根的路径。"
    )


def _pick_template_filename(p: RuntimeExperimentParams) -> str:
    """根据 (feature_type, model_type) 选择 configs/ 下模板。"""
    key = (p.feature_type.lower().strip(), p.model_type.lower().strip())
    return _TEMPLATE_FILE[key]


def _merge_template_with_overrides(p: RuntimeExperimentParams) -> dict[str, Any]:
    """
    加载模板并应用覆盖项，返回合并后的完整配置 dict（可直接 dump，无需 extends）。
    """
    template_name = _pick_template_filename(p)
    template_path = _ROOT / "configs" / template_name
    if not template_path.is_file():
        raise FileNotFoundError(f"模板不存在: {template_path}")

    # load_config 会递归解析 extends，得到与命令行使用该模板时一致的完整配置
    cfg: dict[str, Any] = copy.deepcopy(load_config(template_path))

    # 时间戳 + 短随机，保证 experiment.name 唯一，且与落盘文件名可对应
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    short = p.model_type.lower().strip()[:8]
    uid = uuid.uuid4().hex[:8]
    exp_name = f"runtime_{ts}_{short}_{uid}"

    cfg.setdefault("experiment", {})
    cfg["experiment"]["name"] = exp_name
    cfg["experiment"]["seed"] = int(p.seed)

    cfg.setdefault("data", {})
    cfg["data"]["path"] = _resolve_dataset_path_relative(p.dataset_name)
    _tc = (p.text_col or "").strip()
    _lc = (p.label_col or "").strip()
    if _tc:
        cfg["data"]["text_col"] = _tc
    if _lc:
        cfg["data"]["label_col"] = _lc

    cfg.setdefault("cv", {})
    # 与前端 ExperimentConfigPage 一致：2～20 折
    folds = max(2, min(20, int(p.k_fold)))
    cfg["cv"]["n_splits"] = folds
    cfg["cv"]["shuffle"] = bool(p.cv_shuffle)

    # 稳定性：仅 ML；与 configs/tfidf_nb_stability.yaml 语义一致
    is_ml = p.model_type.lower() in ("nb", "rf")
    if p.stability_enabled and is_ml:
        cfg["stability"] = {
            "enabled": True,
            "seeds": [42, 52, 62, 72, 82],
        }
    else:
        # 显式关闭，避免模板里曾带 stability 残留（若模板有）
        cfg["stability"] = {"enabled": False}

    return cfg


def build_runtime_config_file(
    p: RuntimeExperimentParams,
    *,
    output_dir: Path | None = None,
) -> tuple[Path, str]:
    """
    生成临时 YAML 并写入磁盘。

    :param p: 运行时参数
    :param output_dir: 默认 psych_text_cls_system/runtime_configs/
    :return: (生成的 yaml 绝对路径, experiment.name)
    """
    _validate_params(p)
    cfg = _merge_template_with_overrides(p)

    out_dir = output_dir if output_dir is not None else (_ROOT / "runtime_configs")
    out_dir.mkdir(parents=True, exist_ok=True)

    exp_name = str(cfg["experiment"]["name"])
    safe_file = f"{exp_name}.yaml"
    out_path = out_dir / safe_file

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(
            "# 本文件由 runtime_config_generator 自动生成（已合并模板，无 extends）。\n"
            "# 可安全删除；请勿当作长期固定配置。\n"
        )
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, default_flow_style=False)

    _seed = cfg.get("experiment", {}).get("seed")
    _n_splits = cfg.get("cv", {}).get("n_splits")
    _stab = cfg.get("stability", {}).get("enabled")
    _LOG.info(
        "[参数联调] 临时 YAML 已落盘 path=%s | 写入值 experiment.seed=%s cv.n_splits=%s stability.enabled=%s",
        out_path.resolve(),
        _seed,
        _n_splits,
        _stab,
    )

    return out_path.resolve(), exp_name


def delete_runtime_config_file(path: Path) -> None:
    """实验结束后删除临时文件（仅删除 runtime_configs 下、以 runtime_ 开头的 yaml）。"""
    try:
        path = path.resolve()
        root = (_ROOT / "runtime_configs").resolve()
        if not str(path).startswith(str(root)):
            return
        if path.is_file() and path.suffix == ".yaml" and path.name.startswith("runtime_"):
            path.unlink()
    except OSError:
        pass


def config_rel_path_for_run_py(absolute_yaml_path: Path) -> str:
    """
    传给 run.py 的 --config 参数：相对 psych_text_cls_system 根目录的正斜杠路径。
    """
    rel = absolute_yaml_path.resolve().relative_to(_ROOT.resolve())
    return str(rel).replace("\\", "/")


# ---------------------------------------------------------------------------
# 参数映射说明（文档）
# ---------------------------------------------------------------------------
"""
【前端 / API 字段 → psych_text_cls_system 配置】

| 外部字段           | 写入位置                    | 说明 |
|--------------------|-----------------------------|------|
| dataset_name       | data.path                   | 解析为相对项目根或绝对路径 |
| feature_type       | 间接：决定选用哪个模板       | tfidf→NB/RF/RNN/BiLSTM；bert→仅 bert 模板 |
| model_type         | 间接：决定模板 + model.*    | 与模板内 model.family/name 一致 |
| k_fold             | cv.n_splits                 | 须 >1 |
| seed               | experiment.seed             | 整数 |
| stability_enabled  | stability.enabled + seeds   | 仅 nb/rf 为 True 时写多种子 |
| cv_shuffle         | cv.shuffle                  | 分层前是否 shuffle |
| text_col           | data.text_col               | 可选；省略则默认 text，并支持常见中文列名自动识别 |
| label_col          | data.label_col              | 可选；省略则默认 label，并支持「类别」等自动识别 |

【若未来 yaml 结构变化】

- 优先在「模板 configs/*.yaml」中增字段，本模块只覆盖已知键；
- 若新增必填字段，在 _merge_template_with_overrides 中 cfg.setdefault 或显式赋值；
- 若新增模型类型，在 _TEMPLATE_FILE 增加 (feature, model)→模板 映射，并保证模板存在。
"""
