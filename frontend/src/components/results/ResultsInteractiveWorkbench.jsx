import React from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import ResultCardShell from "./ResultCardShell.jsx";
import { getResultFileUrl } from "../../api/experimentApi.js";
import { METRIC_HINTS } from "../../data/resultsMetricHints.js";
import { formatMeanStd } from "../../data/demoEvaluation.js";
import ImmersiveCard from "../immersive/ImmersiveCard.jsx";

/**
 * @param {{ metrics: object | null }} props
 * @returns {Array<{ id: string, label: string, short: string, mean: number, std: number, formatted: string }>}
 */
function metricsToTileData(metrics) {
  if (!metrics || typeof metrics !== "object") return [];

  const fromNested = () => {
    const fmt = (block) => {
      if (!block || typeof block.mean !== "number") return null;
      const std = typeof block.std === "number" ? block.std : 0;
      return { mean: block.mean, std, text: formatMeanStd(block.mean, std) };
    };
    const acc = fmt(metrics.accuracy);
    const p = fmt(metrics.precision);
    const r = fmt(metrics.recall);
    const f = fmt(metrics.f1);
    const out = [];
    if (acc) out.push({ id: "accuracy", label: "Accuracy", short: "Acc", ...acc, formatted: acc.text });
    if (p) out.push({ id: "precision", label: "Precision (macro)", short: "P", ...p, formatted: p.text });
    if (r) out.push({ id: "recall", label: "Recall (macro)", short: "R", ...r, formatted: r.text });
    if (f) out.push({ id: "f1", label: "F1 (macro)", short: "F1", ...f, formatted: f.text });
    return out;
  };

  const fromFlat = () => {
    const acc =
      metrics.accuracy_mean != null
        ? { mean: metrics.accuracy_mean, std: metrics.accuracy_std ?? 0, text: formatMeanStd(metrics.accuracy_mean, metrics.accuracy_std ?? 0) }
        : null;
    const p =
      metrics.precision_macro_mean != null
        ? {
            mean: metrics.precision_macro_mean,
            std: metrics.precision_macro_std ?? 0,
            text: formatMeanStd(metrics.precision_macro_mean, metrics.precision_macro_std ?? 0),
          }
        : null;
    const r =
      metrics.recall_macro_mean != null
        ? {
            mean: metrics.recall_macro_mean,
            std: metrics.recall_macro_std ?? 0,
            text: formatMeanStd(metrics.recall_macro_mean, metrics.recall_macro_std ?? 0),
          }
        : null;
    const f =
      metrics.f1_macro_mean != null
        ? {
            mean: metrics.f1_macro_mean,
            std: metrics.f1_macro_std ?? 0,
            text: formatMeanStd(metrics.f1_macro_mean, metrics.f1_macro_std ?? 0),
          }
        : null;
    const out = [];
    if (acc) out.push({ id: "accuracy", label: "Accuracy", short: "Acc", mean: acc.mean, std: acc.std, formatted: acc.text });
    if (p) out.push({ id: "precision", label: "Precision (macro)", short: "P", mean: p.mean, std: p.std, formatted: p.text });
    if (r) out.push({ id: "recall", label: "Recall (macro)", short: "R", mean: r.mean, std: r.std, formatted: r.text });
    if (f) out.push({ id: "f1", label: "F1 (macro)", short: "F1", mean: f.mean, std: f.std, formatted: f.text });
    return out;
  };

  if (metrics.accuracy && typeof metrics.accuracy.mean === "number") return fromNested();
  if (metrics.accuracy_mean !== undefined) return fromFlat();
  return [];
}

function TabButton({ active, children, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`relative rounded-2xl border px-3.5 py-2 text-sm transition-colors ${
        active
          ? "border-teal-300/70 bg-teal-50/90 font-medium text-teal-900 shadow-soft dark:border-teal-700/50 dark:bg-slate-800/70 dark:text-teal-100"
          : "border-teal-100/50 bg-white/40 text-healing-text/85 hover:border-teal-200/60 hover:bg-teal-50/40 dark:border-white/10 dark:bg-slate-900/35 dark:hover:bg-slate-800/50"
      }`}
    >
      {children}
    </button>
  );
}

function MetricTile({ tile }) {
  const hint = METRIC_HINTS[tile.id];
  const [open, setOpen] = React.useState(false);
  const reduceMotion = useReducedMotion();

  return (
    <motion.div
      // 中文说明：数字浮现用 very subtle 的 opacity/translateY，避免“炫技感”
      initial={reduceMotion ? false : { opacity: 0, y: 4 }}
      animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
      className="group"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
    >
      <ImmersiveCard
        // 中文说明：指标卡片允许轻微倾斜，但强度更小，避免影响答辩阅读稳定性
        enableTilt
        strength={5}
        className="relative rounded-[20px] border border-teal-100/50 bg-white/50 px-4 py-4 shadow-soft transition-[box-shadow,border-color,background-color] duration-300 ease-out hover:border-teal-200/55 hover:bg-white/60 hover:shadow-soft-lg dark:border-white/10 dark:bg-slate-900/40 dark:hover:bg-slate-900/55"
      >
        <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-teal-700/50 dark:text-teal-300/45">
          {tile.short}
        </p>
        <p className="mt-1 text-lg font-medium tabular-nums tracking-tight text-healing-text">{tile.formatted}</p>
        <p className="mt-0.5 text-xs text-healing-muted">{tile.label}</p>

        {hint ? (
          <div
            className={`pointer-events-none absolute bottom-full left-1/2 z-20 mb-2 w-[min(100vw-2rem,280px)] -translate-x-1/2 rounded-2xl border border-teal-100/60 bg-white/95 px-3.5 py-3 text-left text-xs leading-relaxed text-healing-text shadow-soft-md backdrop-blur-md transition-opacity dark:border-white/10 dark:bg-slate-900/95 ${
              open ? "opacity-100" : "opacity-0"
            }`}
            role="tooltip"
          >
            <p className="font-medium text-teal-900/90 dark:text-teal-100/90">{hint.title}</p>
            <p className="mt-1.5 text-healing-muted">{hint.body}</p>
          </div>
        ) : null}

        <span className="sr-only">{hint ? `${hint.title}。${hint.body}` : ""}</span>
      </ImmersiveCard>
    </motion.div>
  );
}

function ConfusionMatrixPanel({ imageSrc, caption, serverPath }) {
  const [zoomOpen, setZoomOpen] = React.useState(false);

  React.useEffect(() => {
    if (!zoomOpen) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") setZoomOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [zoomOpen]);

  if (!imageSrc) {
    return <p className="text-sm text-healing-muted">当前模型未返回混淆矩阵图像路径。</p>;
  }

  return (
    <div className="flex flex-col items-center">
      <button
        type="button"
        // 中文说明：聚焦展示框 —— 用“画框 + 内凹柔光”的感觉强化空间层次
        className="group relative mx-auto w-full max-w-3xl rounded-[22px] border border-teal-100/45 bg-white/35 p-4 text-center shadow-[0_10px_40px_rgba(61,74,72,0.06)] transition-colors hover:border-teal-200/55 hover:bg-white/50 hover:shadow-[0_14px_48px_rgba(61,74,72,0.085)] dark:border-white/10 dark:bg-slate-900/35 dark:hover:bg-slate-900/55"
        onClick={() => setZoomOpen(true)}
        aria-label="放大查看混淆矩阵"
      >
        <div className="result-figure-mat">
          <img
            className="mx-auto h-auto max-h-[min(52vh,480px)] w-full object-contain"
            alt="混淆矩阵"
            src={imageSrc}
            loading="lazy"
            decoding="async"
          />
        </div>
        <span className="mt-3 block text-xs text-teal-700/65 group-hover:text-teal-800 dark:text-teal-300/55 dark:group-hover:text-teal-200/80">
          点击查看大图（Esc 关闭）
        </span>
      </button>
      <p className="mt-5 max-w-2xl text-center text-[14px] leading-relaxed text-healing-muted">{caption}</p>
      {serverPath ? (
        <details className="mt-6 w-full max-w-2xl border-t border-teal-100/50 pt-4 dark:border-white/10">
          <summary className="cursor-pointer select-none text-xs text-healing-muted/90 transition-colors hover:text-healing-muted">
            调试信息 · 服务端相对路径
          </summary>
          <p className="mt-3 rounded-xl bg-slate-900/[0.04] px-3 py-2.5 font-mono text-[10px] leading-relaxed text-healing-muted/75 dark:bg-black/25">
            {serverPath}
          </p>
        </details>
      ) : null}

      {zoomOpen ? (
        <button
          type="button"
          className="fixed inset-0 z-[100] flex cursor-zoom-out items-center justify-center border-0 bg-slate-900/55 p-6 backdrop-blur-sm"
          onClick={() => setZoomOpen(false)}
          aria-label="关闭大图"
        >
          <img
            className="max-h-[92vh] max-w-[96vw] rounded-2xl object-contain shadow-2xl ring-1 ring-white/20"
            alt="混淆矩阵（放大）"
            src={imageSrc}
            onClick={(e) => e.stopPropagation()}
          />
        </button>
      ) : null}
    </div>
  );
}

/**
 * @param {{
 *   runMode: 'live' | 'final' | 'formal',
 *   setRunMode: (m: 'live' | 'final' | 'formal') => void,
 *   hasLiveSession: boolean,
 *   navGroups: Array<{ id: string, title: string, items: Array<{
 *     id: string, label: string, disabled?: boolean, selected?: boolean, onSelect?: () => void
 *   }> }>,
 *   overview: {
 *     dataSource: string,
 *     modelTotal: number,
 *     selectedTitle: string,
 *     paperMain: boolean,
 *     sessionLabel: string,
 *   },
 *   effectiveResult: object | null,
 *   loading: boolean,
 *   error: string,
 *   paperMainHighlight: boolean,
 *   cmCaption: string,
 * }} props
 */
export default function ResultsInteractiveWorkbench({
  runMode,
  setRunMode,
  hasLiveSession,
  navGroups,
  overview,
  effectiveResult,
  loading,
  error,
  paperMainHighlight,
  cmCaption,
}) {
  const [tab, setTab] = React.useState("metrics");
  const [configText, setConfigText] = React.useState("");
  const [configState, setConfigState] = React.useState("idle");
  const reduceMotion = useReducedMotion();

  const tiles = React.useMemo(() => metricsToTileData(effectiveResult?.metrics), [effectiveResult]);

  const cmUrl = effectiveResult?.confusion_matrix_path ? getResultFileUrl(effectiveResult.confusion_matrix_path) : null;
  const cmImageSrc =
    cmUrl ||
    (effectiveResult?.confusion_matrix_png_base64 ? `data:image/png;base64,${effectiveResult.confusion_matrix_png_base64}` : null);

  const configFetchPath = React.useMemo(() => {
    const rd = effectiveResult?.result_dir;
    if (!rd || typeof rd !== "string") return null;
    const clean = rd.replace(/\/$/, "");
    if (!clean.startsWith("results/")) return null;
    return `${clean}/config_used.yaml`;
  }, [effectiveResult]);

  React.useEffect(() => {
    if (tab !== "config") return;
    if (!configFetchPath) {
      setConfigText("");
      setConfigState("none");
      return;
    }
    let cancelled = false;
    setConfigState("loading");
    const url = getResultFileUrl(configFetchPath);
    if (!url) {
      setConfigState("error");
      return;
    }
    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error(`${r.status}`);
        return r.text();
      })
      .then((t) => {
        if (cancelled) return;
        setConfigText(t);
        setConfigState("ok");
      })
      .catch(() => {
        if (cancelled) return;
        setConfigText("");
        setConfigState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [tab, configFetchPath]);

  const configFallbackJson = React.useMemo(() => {
    if (!effectiveResult) return "";
    const snapshot = {
      experiment_name: effectiveResult.experiment_name,
      model_type: effectiveResult.model_type,
      feature_type: effectiveResult.feature_type,
      dataset_name: effectiveResult.dataset_name,
      result_dir: effectiveResult.result_dir,
      summary_path: effectiveResult.summary_path,
      mode: effectiveResult.mode,
      config_used: effectiveResult.config_used,
    };
    return JSON.stringify(snapshot, null, 2);
  }, [effectiveResult]);

  return (
    <div className="flex flex-col gap-6 lg:grid lg:grid-cols-[minmax(220px,260px)_minmax(0,1fr)] lg:items-start lg:gap-8">
      {/* 左侧模型树 */}
      <ImmersiveCard
        as="aside"
        enableTilt
        strength={6}
        className="rounded-[26px] border border-teal-100/55 bg-white/45 p-4 shadow-soft-lg backdrop-blur-xl ring-1 ring-white/40 dark:border-white/10 dark:bg-slate-900/38 dark:ring-white/5 lg:sticky lg:top-24"
      >
        {/* 中文说明：顶部做一条很轻的“光带”，提高悬浮感但不改变配色 */}
        <div className="pointer-events-none absolute inset-x-0 top-0 h-10 bg-gradient-to-b from-white/35 to-transparent dark:from-white/5" />

        <p className="relative text-[11px] font-medium uppercase tracking-[0.14em] text-teal-700/55 dark:text-teal-300/42">模型导航</p>
        <p className="relative mt-1 text-xs leading-relaxed text-healing-muted">按论文结构浏览主结果、补充与展示模型。</p>

        <div className="relative mt-4 space-y-5">
          {navGroups.map((g) => (
            <div key={g.id}>
              <p className="text-xs font-medium text-healing-text/90">{g.title}</p>
              <ul className="mt-2 space-y-1.5">
                {g.items.map((it) => (
                  <li key={it.id}>
                    <ImmersiveCard
                      as="button"
                      enableTilt={!it.disabled}
                      strength={4}
                      type="button"
                      disabled={it.disabled}
                      onClick={it.onSelect}
                      // 中文说明：按钮也仅做“轻微抬升+轻倾斜”，避免像游戏 UI 那样夸张
                      className={`w-full rounded-2xl border px-3 py-2.5 text-left text-sm transition-[box-shadow,background-color,border-color,color] duration-300 ease-out ${
                        it.selected
                          ? "border-teal-300/70 bg-teal-50/90 font-medium text-teal-900 shadow-soft hover:shadow-soft-lg dark:border-teal-700/45 dark:bg-slate-800/65 dark:text-teal-100"
                          : it.disabled
                            ? "cursor-not-allowed border-transparent bg-white/25 text-healing-muted/50 shadow-none dark:bg-slate-900/25"
                            : "border-teal-100/40 bg-white/40 text-healing-text/90 shadow-soft hover:border-teal-200/55 hover:bg-teal-50/35 hover:shadow-soft-lg dark:border-white/10 dark:bg-slate-900/40 dark:hover:bg-slate-800/45"
                      }`}
                    >
                      {it.label}
                    </ImmersiveCard>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </ImmersiveCard>

      <div className="min-w-0 space-y-6">
        {/* 顶部总览 */}
        <div className="rounded-[24px] border border-teal-100/50 bg-gradient-to-r from-teal-50/50 via-white/55 to-cyan-50/35 px-5 py-4 shadow-soft dark:border-white/10 dark:from-slate-800/55 dark:via-slate-900/40 dark:to-slate-900/45">
          <div className="flex flex-col gap-4 md:flex-row md:flex-wrap md:items-center md:justify-between">
            <div>
              <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-teal-700/55 dark:text-teal-300/42">答辩总览</p>
              <p className="mt-1 text-lg font-medium text-healing-text">小样本心理疾病文本分类 · 结果工作台</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={!hasLiveSession}
                onClick={() => setRunMode("live")}
                className={`rounded-2xl border px-4 py-2 text-sm shadow-soft transition-colors ${
                  runMode === "live"
                    ? "border-teal-300/70 bg-white/80 font-medium text-teal-900 dark:border-teal-700/50 dark:bg-slate-800/70 dark:text-teal-100"
                    : hasLiveSession
                      ? "border-teal-100/55 bg-white/40 text-healing-text hover:bg-teal-50/40 dark:border-white/10 dark:bg-slate-900/40"
                      : "cursor-not-allowed border-transparent bg-white/30 text-healing-muted/45 dark:bg-slate-900/30"
                }`}
                title={!hasLiveSession ? "需先从「实验配置」完成一次运行并跳转至本页" : ""}
              >
                现场运行
              </button>
              <button
                type="button"
                onClick={() => setRunMode("final")}
                className={`rounded-2xl border px-4 py-2 text-sm shadow-soft transition-colors ${
                  runMode === "final"
                    ? "border-teal-300/70 bg-white/80 font-medium text-teal-900 dark:border-teal-700/50 dark:bg-slate-800/70 dark:text-teal-100"
                    : "border-teal-100/55 bg-white/40 text-healing-text hover:bg-teal-50/40 dark:border-white/10 dark:bg-slate-900/40"
                }`}
              >
                正式结果 · final_runs
              </button>
              <button
                type="button"
                onClick={() => setRunMode("formal")}
                className={`rounded-2xl border px-4 py-2 text-sm shadow-soft transition-colors ${
                  runMode === "formal"
                    ? "border-teal-300/70 bg-white/80 font-medium text-teal-900 dark:border-teal-700/50 dark:bg-slate-800/70 dark:text-teal-100"
                    : "border-teal-100/55 bg-white/40 text-healing-text hover:bg-teal-50/40 dark:border-white/10 dark:bg-slate-900/40"
                }`}
              >
                正式结果 · 预生成
              </button>
            </div>
          </div>

          <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-2xl border border-white/60 bg-white/40 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/35">
              <dt className="text-xs text-healing-muted">当前数据源</dt>
              <dd className="mt-0.5 font-medium text-healing-text">{overview.dataSource}</dd>
            </div>
            <div className="rounded-2xl border border-white/60 bg-white/40 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/35">
              <dt className="text-xs text-healing-muted">模型总数（本模式可切换）</dt>
              <dd className="mt-0.5 font-medium text-healing-text">{overview.modelTotal}</dd>
            </div>
            <div className="rounded-2xl border border-white/60 bg-white/40 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/35 sm:col-span-2 lg:col-span-1">
              <dt className="text-xs text-healing-muted">当前选中模型</dt>
              <dd className="mt-0.5 font-medium text-healing-text">{overview.selectedTitle}</dd>
            </div>
            <div className="rounded-2xl border border-white/60 bg-white/40 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/35">
              <dt className="text-xs text-healing-muted">论文主结果</dt>
              <dd className="mt-0.5 font-medium text-healing-text">{overview.paperMain ? "是（TF-IDF 主线）" : "否 / 展示或补充"}</dd>
            </div>
            <div className="rounded-2xl border border-white/60 bg-white/40 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/35 sm:col-span-2">
              <dt className="text-xs text-healing-muted">结果会话</dt>
              <dd className="mt-0.5 font-medium text-healing-text">{overview.sessionLabel}</dd>
            </div>
          </dl>
        </div>

        {loading ? <p className="text-sm text-healing-muted">正在加载当前模型结果…</p> : null}
        {error ? (
          <p className="rounded-2xl border border-red-200/60 bg-red-50/70 px-4 py-3 text-sm text-red-800 dark:border-red-900/30 dark:bg-red-900/20 dark:text-red-200/90">
            {error}
          </p>
        ) : null}

        {effectiveResult ? (
          <ResultCardShell eyebrow="互动视图" title="指标 · 混淆矩阵 · 日志与配置" subtitle="使用下方页签切换；指标卡片支持悬停阅读释义。" bodyClassName="!p-0">
            <div className="relative flex flex-wrap gap-2 border-b border-teal-100/45 px-4 py-4 dark:border-white/10 md:px-6">
              {[
                { id: "metrics", label: "指标总览" },
                { id: "matrix", label: "混淆矩阵" },
                { id: "logs", label: "训练日志" },
                { id: "config", label: "配置文件" },
                { id: "notes", label: "实验说明" },
              ].map((t) => (
                <div key={t.id} className="relative">
                  <TabButton active={tab === t.id} onClick={() => setTab(t.id)}>
                    {t.label}
                  </TabButton>
                  {/* 中文说明：下划线指示器用 layoutId 做平滑切换，不做跳动 */}
                  {tab === t.id ? (
                    <motion.div
                      layoutId="tab-underline"
                      className="pointer-events-none absolute -bottom-[10px] left-1/2 h-[2px] w-10 -translate-x-1/2 rounded-full bg-teal-300/70 dark:bg-teal-500/35"
                      transition={{ duration: 0.35, ease: "easeOut" }}
                    />
                  ) : null}
                </div>
              ))}
            </div>

            <div className="px-4 py-6 md:px-8 md:py-8">
              <AnimatePresence mode="wait" initial={false}>
                {tab === "metrics" ? (
                  <motion.div
                    key="metrics"
                    initial={reduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: 4 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                    className="space-y-6"
                  >
                  <p className="text-sm leading-relaxed text-healing-muted">
                    以下为 K 折交叉验证汇总的 Mean ± Std；macro 表示先按类计算再对类平均。请将深度模型结果视为探索性对照。
                  </p>
                  {paperMainHighlight ? (
                    <p className="rounded-2xl border border-teal-200/60 bg-teal-50/60 px-3 py-2 text-xs font-medium text-teal-900/90 dark:border-teal-800/40 dark:bg-slate-800/55 dark:text-teal-100/90">
                      当前模型属于论文主结果线（TF-IDF 传统分类主线），指标卡片支持悬停查看定义说明。
                    </p>
                  ) : null}
                  {/* 指标卡片堆叠底座：两层极轻的“背板”，制造层级与空间感 */}
                  <div className="relative">
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-0 -z-10 rounded-[26px] bg-white/10 shadow-[0_18px_60px_rgba(61,74,72,0.06)]"
                    />
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-0 -z-10 translate-x-2 translate-y-2 rounded-[26px] bg-teal-50/25 shadow-[0_10px_40px_rgba(61,74,72,0.045)] dark:bg-slate-800/20"
                    />

                    <div
                      className={`grid gap-4 sm:grid-cols-2 xl:grid-cols-4 ${paperMainHighlight ? "rounded-[24px] ring-2 ring-teal-200/55 ring-offset-2 ring-offset-white dark:ring-teal-700/40 dark:ring-offset-slate-900" : ""}`}
                    >
                      {tiles.map((tile) => (
                        <MetricTile key={tile.id} tile={tile} />
                      ))}
                    </div>
                  </div>
                  {!tiles.length ? <p className="text-sm text-healing-muted">当前返回中缺少可解析的 metrics 字段。</p> : null}
                  </motion.div>
                ) : null}

                {tab === "matrix" ? (
                  <motion.div
                    key="matrix"
                    initial={reduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: 4 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                  >
                    <ConfusionMatrixPanel
                      imageSrc={cmImageSrc}
                      caption={cmCaption}
                      serverPath={effectiveResult.confusion_matrix_path}
                    />
                  </motion.div>
                ) : null}

                {tab === "logs" ? (
                  <motion.div
                    key="logs"
                    initial={reduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: 4 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                  >
                  {effectiveResult.log_excerpt ? (
                  <pre className="max-h-[min(420px,50vh)] overflow-auto whitespace-pre-wrap break-words rounded-2xl border border-teal-100/35 bg-[#f8f9f7]/90 px-4 py-4 text-[11px] leading-relaxed text-healing-muted shadow-[inset_0_1px_0_rgba(255,255,255,0.6)] dark:border-white/10 dark:bg-slate-900/50 dark:shadow-none">
                    {effectiveResult.log_excerpt}
                  </pre>
                ) : (
                  <p className="text-sm text-healing-muted">暂无日志摘要。</p>
                )}
                  </motion.div>
                ) : null}

                {tab === "config" ? (
                  <motion.div
                    key="config"
                    initial={reduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: 4 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                    className="space-y-4 text-sm leading-relaxed text-healing-muted"
                  >
                  {runMode === "live" && effectiveResult.config_used ? (
                    <p>
                      <span className="text-healing-text/90">临时配置文件（相对项目）：</span>{" "}
                      <span className="font-mono text-xs break-all">{effectiveResult.config_used}</span>
                    </p>
                  ) : null}
                  <p className="text-xs">
                    说明：接口未变更时，仅可经 <code className="rounded bg-teal-50/80 px-1 dark:bg-slate-800/80">/api/result-file</code>{" "}
                    读取 <span className="font-mono">results/</span> 下文件。若下方无法加载 YAML，将回退为结构化字段摘要。
                  </p>
                  {configState === "loading" ? <p>正在尝试读取 config_used.yaml…</p> : null}
                  {configState === "ok" && configText ? (
                    <pre className="max-h-[min(480px,55vh)] overflow-auto rounded-2xl border border-teal-100/40 bg-white/50 p-4 font-mono text-[11px] leading-relaxed dark:border-white/10 dark:bg-slate-900/45">
                      {configText}
                    </pre>
                  ) : null}
                  {(configState === "none" || configState === "error") && (
                    <pre className="max-h-[min(480px,55vh)] overflow-auto rounded-2xl border border-teal-100/40 bg-white/50 p-4 font-mono text-[11px] leading-relaxed dark:border-white/10 dark:bg-slate-900/45">
                      {configFallbackJson}
                    </pre>
                  )}
                  </motion.div>
                ) : null}

                {tab === "notes" ? (
                  <motion.div
                    key="notes"
                    initial={reduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: 4 }}
                    transition={{ duration: 0.25, ease: "easeOut" }}
                    className="space-y-4 text-[15px] leading-relaxed text-healing-text"
                  >
                  <div className="rounded-[20px] border border-teal-100/45 bg-teal-50/35 px-4 py-3 dark:border-white/10 dark:bg-slate-800/40">
                    <p className="font-medium text-teal-900/90 dark:text-teal-100/90">小样本探索性实验</p>
                    <p className="mt-2 text-sm text-healing-muted">
                      本课题聚焦小样本场景下的文本分类可行性：指标波动与混淆结构用于讨论方法差异，不宜外推为临床诊断性能。
                    </p>
                  </div>
                  <div className="rounded-[20px] border border-teal-100/45 bg-white/40 px-4 py-3 dark:border-white/10 dark:bg-slate-900/35">
                    <p className="font-medium text-healing-text">主结果模型 vs 展示模型</p>
                    <p className="mt-2 text-sm text-healing-muted">
                      「主结果模型」采用 TF-IDF 与可解释的传统分类器，作为论文核心对照；「展示模型」包含 RNN / BiLSTM
                      等，用于演示深度学习流程与界面联动，不作为主要结论支撑。
                    </p>
                  </div>
                  <div className="rounded-[20px] border border-teal-100/45 bg-white/40 px-4 py-3 dark:border-white/10 dark:bg-slate-900/35">
                    <p className="font-medium text-healing-text">深度模型与 BERT 补充线</p>
                    <p className="mt-2 text-sm text-healing-muted">
                      冻结 BERT 特征与深度序列模型在本数据规模下更易受噪声与划分影响；平台展示其训练轨迹与混淆模式，但不对其优劣作强结论，强调可复现与透明披露。
                    </p>
                  </div>
                  {effectiveResult.description ? (
                    <div className="rounded-[20px] border border-cyan-100/50 bg-cyan-50/30 px-4 py-3 dark:border-white/10 dark:bg-slate-800/40">
                      <p className="text-xs font-medium uppercase tracking-[0.12em] text-teal-700/55 dark:text-teal-300/42">后端说明</p>
                      <p className="mt-2 text-sm text-healing-muted">{effectiveResult.description}</p>
                    </div>
                  ) : null}
                  <p className="text-xs text-healing-muted">
                    {effectiveResult.message ||
                      "本次实验已完成交叉验证；若 success=false，请根据 error 字段检查落盘文件是否完整。"}
                  </p>
                  </motion.div>
                ) : null}
              </AnimatePresence>
            </div>
          </ResultCardShell>
        ) : !loading && !error ? (
          <p className="text-sm text-healing-muted">请选择左侧模型，或切换运行模式以加载结果。</p>
        ) : null}
      </div>
    </div>
  );
}
