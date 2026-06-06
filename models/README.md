# 心理疾病文本多模型分类对比实验系统

面向本科毕业论文的**可复现实验平台**（非 Web）。支持传统 TF-IDF + 机器学习、字符级 RNN/BiLSTM、BERT 微调，统一进行 **K 折交叉验证**、可选 **多随机种子稳定性分析**、**易混淆类别对**与**论文级表格/图**导出。

## 目录结构

```
psych_text_cls_system/
├── configs/           # YAML 配置（支持 extends: base）
├── data/
│   ├── raw/           # 原始数据放置处
│   ├── processed/     # 中间处理结果
│   └── sample/        # 默认 test_data.csv（text, label）；缺失时可运行 scripts/gen_test_data.py
├── results/           # 运行后生成：logs, tables, figures, predictions, checkpoints
├── src/
│   ├── data/          # 加载、预处理、Dataset
│   ├── features/      # TF-IDF、BERT tokenizer 封装
│   ├── models/        # NB/RF/RNN/BiLSTM/BERT
│   ├── trainers/      # 各范式训练与 CV
│   ├── evaluation/    # 指标、CV、稳定性、混淆对分析
│   ├── visualization/ # 绘图
│   ├── export/        # 论文导出
│   └── main.py
├── run.py
├── requirements.txt
└── README.md
```

## 安装

```bash
cd psych_text_cls_system
pip install -r requirements.txt
```

## 数据格式

CSV 至少包含两列：`text`、`label`（列名可在 `configs/base.yaml` 中修改）。

默认数据路径为 `data/sample/test_data.csv`（52 条，四类均衡：抑郁 / 焦虑 / 精分 / 抑郁伴焦虑）。若文件不存在，`python run.py ...` 会自动调用 `scripts/gen_test_data.py` 生成。

**分层 K 折**要求：每个类别样本数不少于折数（默认 5 折即每类至少 5 条）。

## 运行示例

```bash
# 传统：TF-IDF + 多项式朴素贝叶斯
python run.py --config configs/tfidf_nb.yaml

# 传统：TF-IDF + 随机森林
python run.py --config configs/tfidf_rf.yaml

# 深度学习：字符 RNN / BiLSTM
python run.py --config configs/rnn.yaml
python run.py --config configs/bilstm.yaml

# BERT 微调（首次运行会下载 bert-base-chinese）
python run.py --config configs/bert.yaml
```

## 全模块韧性测试（失败不中断）

依次跑完 TF-IDF+NB、TF-IDF+RF、RNN、BiLSTM、BERT、稳定性；**任一实验失败不会终止后续**，错误写入 `results/logs/full_module_test_*.log`，汇总见 `results/TEST_RUN_SUMMARY.md`。

```bash
python scripts/run_all_modules_tests.py
# 资源有限时可跳过 BERT：
python scripts/run_all_modules_tests.py --skip-bert
```

## 稳定性分析（多随机种子 × 五折 CV）

在 `configs/base.yaml` 或具体实验配置中设置：

```yaml
stability:
  enabled: true
  seeds: [42, 52, 62, 72, 82]
```

仅 **`model.family: ml`** 时生效；会输出：

- `results/tables/*_stability_per_seed.csv`：每个 seed 的 accuracy / f1 的 K 折均值与 fold 内 std
- `results/tables/*_stability_overall.json`：跨种子 **mean ± std（ddof=1）**、极差、波动提示
- `results/tables/*_stability_report.md`：中文可读稳定性说明
- `results/figures/*_stability_line.png`、`*_stability_box.png`、`*_stability_bar.png`

## 固定文件名汇总（答辩/检查用）

每次实验结束会自动更新（聚合历史 `*_summary.csv` 等）：

| 路径 | 说明 |
|------|------|
| `results/tables/model_performance.csv` | 各实验 `*_summary` 合并（列含 `experiment_id`） |
| `results/tables/stability_results.csv` | 本次若启用稳定性则写入 per-seed；否则仅表头 |
| `results/figures/confusion_matrix.png` | 当前实验混淆矩阵（或最新可用副本） |
| `results/figures/stability_plot.png` | 稳定性折线（或箱线/条形），无则占位图 |
| `results/figures/model_compare.png` | 多实验指标柱状对比（或单次 `paper_model_bar`） |
| `results/predictions/predictions_manifest.csv` | 各 `*_oof_predictions.csv` 索引 |
| `results/logs/latest_run.log` | 最近一次运行日志副本 |

不重新训练仅刷新固定文件：`python scripts/refresh_canonical_outputs.py`

## 输出说明

| 路径 | 内容 |
|------|------|
| `results/tables/*_summary.csv` | 各指标 Mean ± Std |
| `results/tables/*_fold_metrics.csv` | 每折指标 |
| `results/tables/*_classification_report.txt` | sklearn classification_report |
| `results/predictions/*_oof_predictions.csv` | 交叉验证 OOF 预测 |
| `results/figures/*_confusion_matrix.png` | 混淆矩阵热图 |
| `results/tables/*_confusion_pairs.csv` | 易混淆类别对统计 |
| `results/checkpoints/` | 深度学习/BERT 各折最佳权重 |

## 易混淆类别对

默认重点对（可在 `configs/base.yaml` 的 `confusion_focus.pairs` 修改）：

- 抑郁 vs 精分  
- 抑郁 vs 抑郁伴焦虑  
- 焦虑 vs 抑郁伴焦虑  

若标签名在数据中不存在，程序会提示并跳过，不中断运行。

## 论文导出

每次实验结束若 `paper_export.enabled: true`，会生成 `results/tables/{实验名}_paper_*.csv`（及 xlsx，若环境支持）与性能对比柱状图。

## 模块职责简述

- **loader.py**：读 CSV、类别分布统计  
- **cv_runner.py / train_*.py**：训练与 K 折编排  
- **stability.py**：多 seed 重复 CV  
- **confusion_analysis.py**：误分类对排名与 `analyze_focus_pairs`  
- **paper_export.py**：汇总论文用表格与图  

## 命令行参数

```
python run.py --config configs/tfidf_nb.yaml [--no-figures]
```

`--no-figures` 仍会生成混淆矩阵等核心图（当前实现中主要跳过部分附加图；可按需扩展）。
