import React from "react";
import { useLocation } from "react-router-dom";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import GlassCard from "../components/GlassCard.jsx";
import ResultCardShell from "../components/results/ResultCardShell.jsx";
import ResultsInteractiveWorkbench from "../components/results/ResultsInteractiveWorkbench.jsx";
import ConfusionMatrixHeatmap from "../components/ConfusionMatrixHeatmap.jsx";
import ConfusablePairsTable from "../components/ConfusablePairsTable.jsx";
import StabilityBoxPlot from "../components/StabilityBoxPlot.jsx";
import {
  getFinalResult,
  getFormalExperiment,
  getResultFileUrl,
  listFinalResults,
  listFormalExperiments,
} from "../api/experimentApi.js";
import {
  CLASS_LABELS,
  confusionMatrixCounts,
  confusablePairsDemo,
  modelPerformance,
  modelShortNames,
  stabilityMacroF1BySeed,
  formatMeanStd,
} from "../data/demoEvaluation.js";

const MODEL_IDS = ["nb", "rf", "rnn", "bilstm", "bert"];

const LINE_STYLES = {
  nb: { stroke: "rgba(56, 130, 126, 0.88)", dot: "rgba(56, 130, 126, 0.5)" },
  rf: { stroke: "rgba(72, 160, 168, 0.9)", dot: "rgba(72, 160, 168, 0.55)" },
  rnn: { stroke: "rgba(100, 180, 175, 0.85)", dot: "rgba(100, 180, 175, 0.5)" },
  bilstm: { stroke: "rgba(45, 140, 145, 0.88)", dot: "rgba(45, 140, 145, 0.5)" },
  bert: { stroke: "rgba(30, 110, 120, 0.9)", dot: "rgba(30, 110, 120, 0.45)" },
};

const axisStyle = { fill: "#5c6e6c", fontSize: 11 };
const gridColor = "rgba(80, 120, 120, 0.06)";

const DISCLAIMER = "结果仅供研究参考，不构成医疗建议。";

const CM_FIGURE_CAPTION =
  "该图用于观察不同心理疾病类别之间的混淆情况，为后续误分类分析提供依据。颜色深浅仅表示相对计数，不可替代专业判断。";

/** @returns {'nb'|'rf'|'bert'|'rnn'|'bilstm'|null} */
function inferModelSlot(experimentName) {
  const s = String(experimentName || "").toLowerCase();
  if (/\bbilstm\b/.test(s) || s.includes("bilstm")) return "bilstm";
  if (/\brnn\b/.test(s) || s.includes("char_rnn")) return "rnn";
  if (s.includes("bert")) return "bert";
  if (s.includes("random_forest") || /\brf\b/.test(s) || s.includes("tfidf_rf")) return "rf";
  if (s.includes("naive") || /\bnb\b/.test(s) || s.includes("bernoulli")) return "nb";
  if (s.includes("tfidf_rf") || s.includes("tfidf-rf")) return "rf";
  if (s.includes("tfidf_nb") || s.includes("tfidf-nb")) return "nb";
  return null;
}

function formatRowFromFlatMetrics(m) {
  if (!m || typeof m !== "object") return null;
  const acc = formatMeanStd(m.accuracy_mean, m.accuracy_std);
  const p = formatMeanStd(m.precision_macro_mean, m.precision_macro_std);
  const r = formatMeanStd(m.recall_macro_mean, m.recall_macro_std);
  const f1 = formatMeanStd(m.f1_macro_mean, m.f1_macro_std);
  return { acc, p, r, f1 };
}

function formatRowFromNestedMetrics(m) {
  if (!m || typeof m !== "object") return null;
  const fmt = (block) => {
    if (!block || typeof block.mean !== "number") return "—";
    return formatMeanStd(block.mean, block.std ?? 0);
  };
  return {
    acc: fmt(m.accuracy),
    p: fmt(m.precision),
    r: fmt(m.recall),
    f1: fmt(m.f1),
  };
}

function formatMetricsRow(metrics) {
  if (!metrics) return null;
  if (metrics.accuracy && typeof metrics.accuracy.mean === "number") {
    return formatRowFromNestedMetrics(metrics);
  }
  if (metrics.accuracy_mean !== undefined) {
    return formatRowFromFlatMetrics(metrics);
  }
  return null;
}

function findFinalItem(finalItems, name) {
  return finalItems.find((x) => x.experiment_name === name);
}

function pickFormalItem(formalItems, experimentName) {
  return formalItems.find((x) => x.experiment_name === experimentName) || null;
}

function buildLiveNavGroups(apiResult) {
  const slot = inferModelSlot(apiResult?.experiment_name);
  if (!slot) {
    return [
      {
        id: "live",
        title: "现场运行",
        items: [
          {
            id: "live-current",
            label: apiResult?.experiment_name || "本次任务",
            disabled: false,
            selected: true,
            onSelect: () => {},
          },
        ],
      },
    ];
  }

  const mk = (id, label) => ({
    id: `live-${id}`,
    label,
    disabled: slot !== id,
    selected: slot === id,
    onSelect: () => {},
  });

  return [
    { id: "main", title: "主结果模型", items: [mk("nb", "TF-IDF + NB"), mk("rf", "TF-IDF + RF")] },
    { id: "sup", title: "补充模型", items: [mk("bert", "BERT Frozen Features")] },
    { id: "demo", title: "展示模型", items: [mk("rnn", "RNN"), mk("bilstm", "BiLSTM")] },
  ];
}

function buildFinalNavGroups(finalItems, selectedFinalName, setSelectedFinalName) {
  const row = (name, label) => {
    const it = findFinalItem(finalItems, name);
    const available = !!(it && it.ok !== false);
    return {
      id: name,
      label,
      disabled: !available,
      selected: selectedFinalName === name,
      onSelect: () => {
        if (available) setSelectedFinalName(name);
      },
    };
  };

  return [
    {
      id: "main",
      title: "主结果模型",
      items: [row("final_tfidf_nb_original", "TF-IDF + NB"), row("final_tfidf_rf_original", "TF-IDF + RF")],
    },
    { id: "sup", title: "补充模型", items: [row("final_bert_frozen_original", "BERT Frozen Features")] },
    { id: "demo", title: "展示模型", items: [row("demo_rnn_original", "RNN"), row("demo_bilstm_original", "BiLSTM")] },
  ];
}

function buildFormalNavGroups(formalItems, selectedFormalKey, setSelectedFormalKey) {
  const row = (experimentName, label) => {
    const it = pickFormalItem(formalItems, experimentName);
    const key = it ? `${it.result_dir}::${it.experiment_name}` : `missing::${experimentName}`;
    return {
      id: key,
      label,
      disabled: !it,
      selected: !!(it && selectedFormalKey === key),
      onSelect: () => {
        if (it) setSelectedFormalKey(key);
      },
    };
  };

  return [
    { id: "main", title: "主结果模型", items: [row("tfidf_nb", "TF-IDF + NB"), row("tfidf_rf", "TF-IDF + RF")] },
    { id: "sup", title: "补充模型", items: [row("bert_frozen", "BERT Frozen Features")] },
    { id: "demo", title: "展示模型", items: [row("char_rnn", "RNN"), row("char_bilstm", "BiLSTM")] },
  ];
}

function finalDisplayLabel(name) {
  const map = {
    final_tfidf_nb_original: "TF-IDF + NB",
    final_tfidf_rf_original: "TF-IDF + RF",
    final_bert_frozen_original: "BERT Frozen Features",
    demo_rnn_original: "RNN",
    demo_bilstm_original: "BiLSTM",
  };
  return map[name] || name;
}

function formalDisplayLabelFromKey(selectedFormalKey, formalItems) {
  if (!selectedFormalKey) return "—";
  const [, exp] = selectedFormalKey.split("::");
  const map = {
    tfidf_nb: "TF-IDF + NB",
    tfidf_rf: "TF-IDF + RF",
    bert_frozen: "BERT Frozen Features",
    char_rnn: "RNN",
    char_bilstm: "BiLSTM",
  };
  return map[exp] || exp || "—";
}

export default function ExperimentResults() {
  const location = useLocation();
  const apiResult = location.state?.apiResult;

  const [runMode, setRunMode] = React.useState(() => (apiResult ? "live" : "final"));

  const [formalItems, setFormalItems] = React.useState([]);
  /** 列表接口（final-results / formal-experiments）与详情接口分开展示，避免列表先结束把 loading 置 false 时出现空白误提示 */
  const [catalogLoading, setCatalogLoading] = React.useState(false);
  const [detailLoading, setDetailLoading] = React.useState(false);
  const [formalError, setFormalError] = React.useState("");
  const [selectedFormalKey, setSelectedFormalKey] = React.useState("");

  const [finalItems, setFinalItems] = React.useState([]);
  const [selectedFinalName, setSelectedFinalName] = React.useState("");
  const [finalResult, setFinalResult] = React.useState(null);
  const [formalResult, setFormalResult] = React.useState(null);

  React.useEffect(() => {
    if (runMode !== "formal") return;
    let cancelled = false;
    setCatalogLoading(true);
    listFormalExperiments()
      .then((j) => {
        if (cancelled) return;
        const items = Array.isArray(j.items) ? j.items : [];
        setFormalItems(items);
        if (items.length && !selectedFormalKey) {
          const prefer = ["tfidf_nb", "tfidf_rf", "bert_frozen", "char_rnn", "char_bilstm"];
          let pick = null;
          for (const name of prefer) {
            const found = items.find((x) => x.experiment_name === name);
            if (found) {
              pick = found;
              break;
            }
          }
          const first = pick || items[0];
          if (first) setSelectedFormalKey(`${first.result_dir}::${first.experiment_name}`);
        }
      })
      .catch((e) => {
        if (cancelled) return;
        setFormalError(e?.message || String(e));
      })
      .finally(() => {
        if (cancelled) return;
        setCatalogLoading(false);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runMode]);

  React.useEffect(() => {
    if (runMode !== "formal") return;
    if (!selectedFormalKey) return;
    const [result_dir, experiment_name] = selectedFormalKey.split("::");
    if (!result_dir || !experiment_name) return;
    let cancelled = false;
    setDetailLoading(true);
    setFormalError("");
    getFormalExperiment({ result_dir, experiment_name })
      .then((j) => {
        if (cancelled) return;
        setFormalResult(j);
      })
      .catch((e) => {
        if (cancelled) return;
        setFormalError(e?.message || String(e));
      })
      .finally(() => {
        if (cancelled) return;
        setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedFormalKey, runMode]);

  React.useEffect(() => {
    if (runMode !== "final") return;
    let cancelled = false;
    setCatalogLoading(true);
    setFormalError("");
    listFinalResults()
      .then((j) => {
        if (cancelled) return;
        const items = Array.isArray(j.items) ? j.items : [];
        setFinalItems(items);
        const prefer = [
          "final_tfidf_nb_original",
          "final_tfidf_rf_original",
          "final_bert_frozen_original",
          "demo_rnn_original",
          "demo_bilstm_original",
        ];
        if (!selectedFinalName) {
          let pick = null;
          for (const name of prefer) {
            const found = items.find((x) => x.experiment_name === name && x.ok !== false);
            if (found) {
              pick = found;
              break;
            }
          }
          const firstOk = pick || items.find((x) => x.ok) || items[0];
          if (firstOk) setSelectedFinalName(firstOk.experiment_name);
        }
      })
      .catch((e) => {
        if (cancelled) return;
        setFormalError(e?.message || String(e));
      })
      .finally(() => {
        if (cancelled) return;
        setCatalogLoading(false);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runMode]);

  React.useEffect(() => {
    if (runMode !== "final") return;
    if (!selectedFinalName) return;
    let cancelled = false;
    setDetailLoading(true);
    setFormalError("");
    getFinalResult(selectedFinalName)
      .then((j) => {
        if (cancelled) return;
        setFinalResult(j);
      })
      .catch((e) => {
        if (cancelled) return;
        setFormalError(e?.message || String(e));
      })
      .finally(() => {
        if (cancelled) return;
        setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [runMode, selectedFinalName]);

  React.useEffect(() => {
    if (runMode === "final") {
      setFormalResult(null);
    }
    if (runMode === "formal") {
      setFinalResult(null);
    }
  }, [runMode]);

  const effectiveResult =
    runMode === "live" ? apiResult || null : runMode === "final" ? finalResult : formalResult;

  const row = effectiveResult?.metrics ? formatMetricsRow(effectiveResult.metrics) : null;
  const runOk = apiResult && apiResult.success !== false && row;

  const paperMain =
    runMode === "final" &&
    effectiveResult &&
    effectiveResult.mode === "final" &&
    typeof effectiveResult.experiment_name === "string" &&
    effectiveResult.experiment_name.startsWith("final_tfidf_");

  const paperMainExtended =
    paperMain ||
    (runMode === "formal" &&
      effectiveResult &&
      typeof effectiveResult.experiment_name === "string" &&
      ["tfidf_nb", "tfidf_rf"].includes(effectiveResult.experiment_name));

  const paperMainHighlight =
    runMode === "live"
      ? false
      : runMode === "final"
        ? paperMain
        : !!(effectiveResult && ["tfidf_nb", "tfidf_rf"].includes(effectiveResult.experiment_name));

  const navGroups = React.useMemo(() => {
    if (runMode === "live" && apiResult) return buildLiveNavGroups(apiResult);
    if (runMode === "final") return buildFinalNavGroups(finalItems, selectedFinalName, setSelectedFinalName);
    if (runMode === "formal") return buildFormalNavGroups(formalItems, selectedFormalKey, setSelectedFormalKey);
    return [];
  }, [runMode, apiResult, finalItems, selectedFinalName, formalItems, selectedFormalKey]);

  const flatNav = React.useMemo(() => navGroups.flatMap((g) => g.items), [navGroups]);
  const modelTotal = flatNav.filter((x) => !x.disabled).length;

  const selectedTitle = React.useMemo(() => {
    if (runMode === "live" && apiResult) {
      const slot = inferModelSlot(apiResult.experiment_name);
      if (!slot) return apiResult.experiment_name || "本次任务";
      const hit = flatNav.find((x) => x.selected);
      return hit?.label || apiResult.experiment_name;
    }
    if (runMode === "final") return finalDisplayLabel(selectedFinalName);
    if (runMode === "formal") return formalDisplayLabelFromKey(selectedFormalKey, formalItems);
    return "—";
  }, [runMode, apiResult, flatNav, selectedFinalName, selectedFormalKey, formalItems]);

  const dataSource =
    effectiveResult?.dataset_name ||
    (runMode === "formal" && formalItems[0]?.dataset_slug) ||
    (runMode === "final" && findFinalItem(finalItems, selectedFinalName)?.dataset_name) ||
    "—";

  const sessionLabel =
    runMode === "live"
      ? "现场运行 · POST /api/run-experiment 同步返回"
      : runMode === "final"
        ? "正式结果 · psych_text_cls_system/results/final_runs"
        : "正式结果 · psych_text_cls_system/results/formal（预生成）";

  const overview = {
    dataSource,
    modelTotal,
    selectedTitle,
    paperMain: paperMainExtended,
    sessionLabel,
  };

  return (
    <div className="space-y-10 md:space-y-12">
      <header className="space-y-4">
        <p className="text-xs font-medium uppercase tracking-[0.15em] text-teal-700/55 dark:text-teal-300/45">
          实验结果分析
        </p>
        <h1 className="text-2xl font-medium tracking-tight text-healing-text">模型对比与结果展示平台</h1>
        <p className="max-w-3xl text-[15px] leading-relaxed text-healing-muted">
          本页为毕业设计答辩优化的「互动式工作台」：左侧按主结果 / 补充 / 展示分层导航，右侧以页签组织指标、混淆矩阵、日志与说明。下方仍保留多模型参考演示区块，便于撰写「实验与分析」章节时对照版式。
        </p>
        <div
          role="note"
          className="rounded-[24px] border border-teal-200/45 bg-gradient-to-r from-teal-50/90 via-cyan-50/45 to-teal-50/65 px-5 py-3.5 text-sm leading-relaxed text-teal-900/85 shadow-soft dark:border-teal-900/30 dark:from-slate-800/80 dark:via-slate-800/58 dark:to-slate-800/72 dark:text-teal-100/85"
        >
          {DISCLAIMER}
        </div>
      </header>

      <ResultsInteractiveWorkbench
        runMode={runMode}
        setRunMode={(m) => {
          setRunMode(m);
          setFormalError("");
          if (m === "final") setFormalResult(null);
          if (m === "formal") setFinalResult(null);
        }}
        hasLiveSession={!!apiResult}
        navGroups={navGroups}
        overview={overview}
        effectiveResult={effectiveResult}
        loading={catalogLoading || detailLoading}
        error={formalError}
        paperMainHighlight={paperMainHighlight}
        cmCaption={CM_FIGURE_CAPTION}
      />

      {/* 参考演示区（与单次 API 结果独立） */}
      <section className="space-y-4">
        <p className="text-center text-[13px] leading-relaxed text-healing-muted/95">
          以下为界面内置的多模型参考演示，与上方互动工作台相互独立。
        </p>
      </section>

      <section id="performance" className="scroll-mt-24">
        <ResultCardShell
          eyebrow={apiResult ? "参考演示" : "内置演示"}
          title={apiResult ? "多模型性能对比（演示）" : "多模型性能对比"}
          subtitle="K 折交叉验证汇总；Precision / Recall / F1 均为宏平均（macro）。数值以 Mean ± Std 报告。"
          bodyClassName="!p-0"
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead>
                <tr className="border-b border-teal-100/50 text-xs font-medium text-healing-muted dark:border-white/10">
                  <th className="px-6 py-3.5">模型</th>
                  <th className="px-6 py-3.5">Accuracy</th>
                  <th className="px-6 py-3.5">Precision (macro)</th>
                  <th className="px-6 py-3.5">Recall (macro)</th>
                  <th className="px-6 py-3.5">F1 (macro)</th>
                </tr>
              </thead>
              <tbody>
                {modelPerformance.map((m) => (
                  <tr
                    key={m.id}
                    className="border-b border-white/40 transition-colors hover:bg-teal-50/25 dark:border-white/5 dark:hover:bg-slate-800/35"
                  >
                    <td className="px-6 py-4">
                      <span className="font-semibold text-healing-text">{m.short}</span>
                      <span className="ml-2 text-xs text-healing-muted">{m.name}</span>
                    </td>
                    <td className="px-6 py-4 tabular-nums text-healing-text/95">
                      {formatMeanStd(m.accuracy.mean, m.accuracy.std)}
                    </td>
                    <td className="px-6 py-4 tabular-nums text-healing-text/95">
                      {formatMeanStd(m.precision.mean, m.precision.std)}
                    </td>
                    <td className="px-6 py-4 tabular-nums text-healing-text/95">
                      {formatMeanStd(m.recall.mean, m.recall.std)}
                    </td>
                    <td className="px-6 py-4 tabular-nums text-healing-text/95">
                      {formatMeanStd(m.f1.mean, m.f1.std)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ResultCardShell>
      </section>

      <section id="stability" className="scroll-mt-24">
        <ResultCardShell
          eyebrow={apiResult ? "参考演示" : "内置演示"}
          title="稳定性分析（演示）"
          subtitle="上图：不同随机种子下各模型的 Macro-F1 折线，观察随种子变化的趋势。下图：同一指标在各模型上的分布（箱线图），关注中位数与离散程度。"
          bodyClassName="space-y-8 px-6 py-6 md:px-8 md:py-8"
        >
          <div className="rounded-2xl border border-white/55 bg-white/40 p-5 dark:border-white/10 dark:bg-slate-900/35">
            <h3 className="text-sm font-medium text-healing-text">折线图 · Macro-F1 与随机种子</h3>
            <p className="mt-1 text-xs text-healing-muted">横轴为种子编号；每条线对应一个模型</p>
            <div className="mt-4 h-72 w-full min-w-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stabilityMacroF1BySeed} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                  <XAxis
                    dataKey="seed"
                    tick={axisStyle}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(s) => `${s}`}
                  />
                  <YAxis
                    domain={[0.52, 0.8]}
                    tick={axisStyle}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: "12px",
                      border: "1px solid rgba(200,230,225,0.9)",
                      background: "rgba(255,255,255,0.95)",
                      fontSize: "12px",
                    }}
                    formatter={(v) => [`${(v * 100).toFixed(2)}%`, ""]}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  {MODEL_IDS.map((id) => (
                    <Line
                      key={id}
                      type="monotone"
                      dataKey={id}
                      name={modelShortNames[id]}
                      stroke={LINE_STYLES[id].stroke}
                      strokeWidth={2}
                      dot={{
                        r: 3,
                        fill: "rgba(255,255,255,0.95)",
                        strokeWidth: 1,
                        stroke: LINE_STYLES[id].dot,
                      }}
                      activeDot={{ r: 5 }}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <StabilityBoxPlot
            seedRows={stabilityMacroF1BySeed}
            shortNames={modelShortNames}
            title="箱线图 · Macro-F1 的分布"
            description="基于与上图相同的多种子结果；箱体为四分位距，粗线为中位数，须线为 min/max。"
            valueKey="macroF1"
          />
        </ResultCardShell>
      </section>

      <section id="confusion" className="scroll-mt-24">
        <ResultCardShell
          eyebrow={apiResult ? "参考演示" : "内置演示"}
          title="混淆矩阵（热力图 · 演示）"
          subtitle="与上方「混淆矩阵」页签相呼应的交互式热力演示：行列对应真实与预测类别，便于理解计数型矩阵的阅读方式。"
          bodyClassName="px-6 py-6 md:px-8 md:py-7"
        >
          <ConfusionMatrixHeatmap labels={CLASS_LABELS} matrix={confusionMatrixCounts} showHeader={false} />
        </ResultCardShell>
      </section>

      <section id="confusable" className="scroll-mt-24">
        <ResultCardShell
          eyebrow={apiResult ? "参考演示" : "内置演示"}
          title="易混淆类别分析（演示）"
          subtitle="列出最容易被相互错分的类别对，辅助讨论模型的薄弱方向与数据难点。"
          bodyClassName="px-6 py-6 md:px-8 md:py-7"
        >
          <ConfusablePairsTable pairs={confusablePairsDemo} showHeader={false} />
        </ResultCardShell>
      </section>

      {effectiveResult?.stability_overall ? (
        <ResultCardShell
          eyebrow="本次实验"
          title="稳定性结果（结构化）"
          subtitle="来自稳定性分析模块的汇总结构，便于与论文中「稳定性」小节对应。"
          bodyClassName="!pb-6 !pt-2 md:!px-8"
        >
          <pre className="max-h-64 overflow-auto rounded-2xl border border-teal-100/35 bg-white/50 p-4 text-xs leading-relaxed text-healing-text dark:border-white/10 dark:bg-slate-900/45">
            {JSON.stringify(effectiveResult.stability_overall, null, 2)}
          </pre>
        </ResultCardShell>
      ) : null}

      <GlassCard className="rounded-[24px] border-teal-200/40 bg-gradient-to-br from-teal-50/50 to-white/60 shadow-soft-md dark:border-teal-900/25 dark:from-slate-800/70 dark:to-slate-900/50">
        <p className="text-center text-sm leading-relaxed text-teal-900/80 dark:text-teal-100/75">{DISCLAIMER}</p>
        <p className="mt-3 text-center text-xs leading-relaxed text-healing-muted">
          若将本系统用于真实临床或干预决策，须经过规范验证与伦理审查；此处界面仅为科研展示与教学演示。
        </p>
      </GlassCard>

      {/* 开发联调：保留对现场结果的快速校验（不展示） */}
      {import.meta.env.DEV && runOk ? (
        <p className="sr-only">
          联调：{getResultFileUrl(apiResult.confusion_matrix_path) ? "混淆矩阵 URL 可解析" : "混淆矩阵 URL 缺失"}
        </p>
      ) : null}
    </div>
  );
}
