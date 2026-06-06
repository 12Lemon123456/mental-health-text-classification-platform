import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import GlassCard from "../components/GlassCard.jsx";
import { DATASET_OPTIONS, FEATURE_OPTIONS } from "../config/experimentOptions.js";
import {
  loadExperimentConfig,
  saveExperimentConfig,
  defaultExperimentConfig,
} from "../config/experimentStorage.js";
import {
  DEFENSE_MODE_INTRO,
  MODEL_DEFENSE_ROLE,
  getDefenseDemoSummary,
} from "../config/defenseDemoHints.js";
import {
  allowedModelsForFeature,
  featureForModelType,
  isSupportedCombo,
  supportRow,
} from "../config/featureModelSupport.js";
import { runExperiment } from "../api/experimentApi.js";

const inputClass =
  "w-full rounded-xl border border-white/45 bg-white/50 px-3 py-2.5 text-sm text-healing-text placeholder:text-healing-muted/45 transition-all duration-500 focus:border-healing-mint/35 focus:outline-none focus:ring-2 focus:ring-teal-200/30 dark:border-white/10 dark:bg-slate-900/45 dark:focus:ring-teal-500/15";

const MODEL_CARDS = [
  {
    id: "nb",
    abbr: "NB",
    title: "朴素贝叶斯",
    desc: "适用于小数据，训练快、可解释性强",
    defenseRole: MODEL_DEFENSE_ROLE.nb,
  },
  {
    id: "rf",
    abbr: "RF",
    title: "随机森林",
    desc: "稳健，对特征扰动相对不敏感",
    defenseRole: MODEL_DEFENSE_ROLE.rf,
  },
  {
    id: "rnn",
    abbr: "RNN",
    title: "循环神经网络",
    desc: "轻量序列建模，适合入门对比",
    defenseRole: MODEL_DEFENSE_ROLE.rnn,
  },
  {
    id: "bilstm",
    abbr: "BiLSTM",
    title: "双向 LSTM",
    desc: "捕获上下文，文本分类常用",
    defenseRole: MODEL_DEFENSE_ROLE.bilstm,
  },
  {
    id: "bert",
    abbr: "BERT",
    title: "BERT 微调",
    desc: "深度语义，数据充足时往往更细腻",
    defenseRole: MODEL_DEFENSE_ROLE.bert,
  },
];

/**
 * 实验配置独立页：卡片分区 + 可视化模型选择 + 柔和蓝绿主按钮
 * 「开始实验」→ POST /api/run-experiment（backend_api）
 * 实验服务连接状态由 Layout 中 ExperimentServiceStatusBar 统一展示
 */
export default function ExperimentConfigPage() {
  const navigate = useNavigate();
  const [cfg, setCfg] = useState(() => loadExperimentConfig());
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const isCompatible = (feature, model) => isSupportedCombo(feature, model);

  // 首屏兜底：修复 localStorage 遗留的不兼容组合（例如 BERT + RNN）
  useEffect(() => {
    if (isCompatible(cfg.feature, cfg.model)) return;
    setCfg((prev) => {
      let next = { ...prev };
      // 优先以 model 为准推导 feature（更符合“我想跑哪个模型”）
      const wantFeature = featureForModelType(next.model);
      next.feature = wantFeature;
      // 再兜底：如果仍不兼容，则选该特征可用的第一个模型
      if (!isCompatible(next.feature, next.model)) {
        const allow = allowedModelsForFeature(next.feature);
        if (allow.length) next.model = allow[0];
      }
      saveExperimentConfig(next);
      return next;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const patch = (p) => {
    setCfg((prev) => {
      let next = { ...prev, ...p };

      // 若用户切换了模型，则自动切换到匹配特征（避免无效组合）
      if (Object.prototype.hasOwnProperty.call(p, "model")) {
        const want = featureForModelType(next.model);
        if (next.feature !== want) next = { ...next, feature: want };
      }

      // 若用户切换了特征但与当前模型不兼容，则自动调整到该特征可用的第一个模型
      if (Object.prototype.hasOwnProperty.call(p, "feature")) {
        if (!isCompatible(next.feature, next.model)) {
          const allow = allowedModelsForFeature(next.feature);
          if (allow.length) next = { ...next, model: allow[0] };
        }
      }

      saveExperimentConfig(next);
      return next;
    });
  };

  /** 随当前特征+模型变化的答辩提示（不阻断提交） */
  const defenseSummary = getDefenseDemoSummary(cfg.feature, cfg.model);
  const stabilityAllowed = cfg.model === "nb" || cfg.model === "rf";
  const comboValid = isCompatible(cfg.feature, cfg.model);
  const comboMeta = supportRow(cfg.feature, cfg.model);
  const allowedNow = allowedModelsForFeature(cfg.feature);

  const disabledReasonForModel = (modelId) => {
    if (isCompatible(cfg.feature, modelId)) return "";
    if (cfg.feature === "bert") return "BERT 特征仅支持 BERT 模型";
    // tfidf 时仅 bert 不可用（后端强约束）
    if (modelId === "bert") return "BERT 模型仅支持 BERT 特征";
    // 兜底（未来扩展）
    return `当前特征（${cfg.feature}）不支持该模型；可用：${allowedNow.join(" / ") || "—"}`;
  };

  /** 收集表单 → 调用 FastAPI → 成功后跳转结果页并携带 JSON */
  const handleStart = async () => {
    setErrorMsg("");
    setRunning(true);
    try {
      // 最终兜底：如果仍是不兼容组合，直接在前端给出明确提示（避免发请求后端 400/422）
      if (!isCompatible(cfg.feature, cfg.model)) {
        throw new Error(
          "当前特征与模型组合不受支持：BERT 特征仅支持 BERT 模型；其余模型请使用 TF-IDF 特征。",
        );
      }
      // 使用当前 React 状态，避免仅依赖 localStorage 时出现与界面不同步的边缘情况
      saveExperimentConfig(cfg);
      const result = await runExperiment(cfg);
      navigate("/results", { state: { apiResult: result } });
    } catch (e) {
      setErrorMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-8 pb-8">
      <header className="space-y-3">
        <p className="text-xs font-medium tracking-[0.18em] text-healing-muted">实验配置</p>
        <h1 className="text-2xl font-medium tracking-tight text-healing-text md:text-[1.65rem]">
          心理疾病文本分类 · 实验参数
        </h1>
        <p className="max-w-2xl text-[15px] leading-relaxed text-healing-muted">
          以下选项与科研流程一致，便于复现实验。界面刻意保持柔和，您可按自己的节奏逐项确认。
        </p>
      </header>

      {/* 答辩演示友好模式：说明性文案，不修改接口、不拦截请求 */}
      <div
        className="rounded-2xl border border-teal-200/45 bg-gradient-to-r from-teal-50/85 via-cyan-50/50 to-emerald-50/60 px-5 py-4 shadow-soft dark:border-teal-800/35 dark:from-teal-950/35 dark:via-slate-800/50 dark:to-emerald-950/25"
        role="region"
        aria-label={DEFENSE_MODE_INTRO.title}
      >
        <p className="text-sm font-medium text-teal-900/90 dark:text-teal-100/90">{DEFENSE_MODE_INTRO.title}</p>
        <ul className="mt-2 list-inside list-disc space-y-1.5 text-[13px] leading-relaxed text-teal-900/80 dark:text-teal-100/75">
          {DEFENSE_MODE_INTRO.bullets.map((line, idx) => (
            <li key={idx}>{line}</li>
          ))}
        </ul>
      </div>

      {/* 1. 数据设置 */}
      <GlassCard className="!p-6 md:!p-8">
        <h2 className="text-sm font-medium text-healing-text">数据设置</h2>
        <p className="mt-1.5 text-xs leading-relaxed text-healing-muted">
          选择训练或评估所用的数据来源；接入后端后可与服务器路径同步。
        </p>
        <div className="mt-5 flex flex-wrap gap-2">
          {DATASET_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => patch({ dataset: opt.value })}
              aria-pressed={cfg.dataset === opt.value}
              className={`interaction-btn rounded-xl px-4 py-2.5 text-left text-sm font-medium ${
                cfg.dataset === opt.value
                  ? "bg-teal-100/35 text-healing-text shadow-soft dark:bg-teal-900/25 dark:text-stone-100"
                  : "bg-white/40 text-healing-muted hover:bg-white/55 dark:bg-slate-800/40"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
        {cfg.dataset === "custom" && (
          <label className="mt-4 block max-w-xl">
            <span className="text-xs text-healing-muted">数据路径或标识（相对 psych_text_cls_system 根目录）</span>
            <input
              type="text"
              value={cfg.customDatasetPath ?? ""}
              onChange={(e) => patch({ customDatasetPath: e.target.value })}
              placeholder="例如：data/sample/test_data.csv 或 docx/sample.xlsx"
              className={`mt-1.5 ${inputClass}`}
            />
          </label>
        )}
        <div className="mt-5 grid max-w-xl gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-xs text-healing-muted">
              文本列名（可选，须与表头完全一致）
            </span>
            <input
              type="text"
              value={cfg.textCol ?? ""}
              onChange={(e) => patch({ textCol: e.target.value })}
              placeholder="留空则自动识别 text / 合并清洗文本 等"
              className={`mt-1.5 ${inputClass}`}
            />
          </label>
          <label className="block">
            <span className="text-xs text-healing-muted">
              标签列名（可选）
            </span>
            <input
              type="text"
              value={cfg.labelCol ?? ""}
              onChange={(e) => patch({ labelCol: e.target.value })}
              placeholder="留空则自动识别 label / 类别 等"
              className={`mt-1.5 ${inputClass}`}
            />
          </label>
        </div>
      </GlassCard>

      {/* 2. 特征设置 */}
      <GlassCard className="!p-6 md:!p-8">
        <h2 className="text-sm font-medium text-healing-text">特征设置</h2>
        <p className="mt-1.5 text-xs text-healing-muted">二选一；与后端特征管线保持一致即可。</p>
        <div
          className="mt-5 flex flex-col gap-3 sm:flex-row"
          role="radiogroup"
          aria-label="特征类型"
        >
          {FEATURE_OPTIONS.map((opt) => (
            <label
              key={opt.value}
              className={`flex flex-1 cursor-pointer items-start gap-3 rounded-2xl border px-4 py-4 transition-all duration-500 ${
                cfg.feature === opt.value
                  ? "border-teal-200/50 bg-white/65 shadow-soft dark:border-teal-800/40 dark:bg-slate-800/55"
                  : "border-white/40 bg-white/35 hover:border-white/55 dark:border-white/10 dark:bg-slate-900/35"
              }`}
            >
              <input
                type="radio"
                name="feature"
                value={opt.value}
                checked={cfg.feature === opt.value}
                onChange={() => patch({ feature: opt.value })}
                className="mt-0.5 h-4 w-4 border-healing-mint/40 text-teal-600/70 focus:ring-teal-300/40"
              />
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-medium text-healing-text">{opt.label}</span>
                  {opt.defenseHint ? (
                    <span className="rounded-full border border-teal-200/50 bg-teal-50/80 px-2 py-0.5 text-[10px] font-medium tracking-wide text-teal-800/85 dark:border-teal-700/40 dark:bg-teal-950/40 dark:text-teal-200/80">
                      {opt.defenseHint}
                    </span>
                  ) : null}
                </span>
                <span className="mt-1 block text-xs leading-relaxed text-healing-muted">{opt.hint}</span>
              </span>
            </label>
          ))}
        </div>
      </GlassCard>

      {/* 3. 模型选择 · 可视化按钮组 */}
      <GlassCard className="!p-6 md:!p-8">
        <h2 className="text-sm font-medium text-healing-text">模型选择</h2>
        <p className="mt-1.5 text-xs leading-relaxed text-healing-muted">
          点选其一；实际是否可用取决于特征与后端实现，此处用于记录实验设计意图。角标仅作答辩场景提示，不限制扩展。
        </p>
        <p className="mt-2 text-[11px] leading-relaxed text-healing-muted/85">
          当前特征 <span className="font-medium text-healing-text/90">{cfg.feature.toUpperCase()}</span> 可用模型：
          <span className="ml-1 font-medium text-teal-800/75 dark:text-teal-200/70">
            {allowedNow.length ? allowedNow.map((x) => x.toUpperCase()).join(" / ") : "—"}
          </span>
        </p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {MODEL_CARDS.map((m) => {
            const active = cfg.model === m.id;
            const defenseTag =
              m.defenseRole === "live" ? "现场演示·推荐" : m.defenseRole === "preload" ? "建议预生成结果" : null;
            const disabled = !isCompatible(cfg.feature, m.id);
            const disabledReason = disabled ? disabledReasonForModel(m.id) : "";
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => patch({ model: m.id })}
                disabled={disabled}
                aria-pressed={active}
                aria-disabled={disabled}
                title={disabledReason}
                className={`interaction-btn rounded-2xl border px-4 py-4 text-left ${
                  active
                    ? "border-teal-300/45 bg-gradient-to-br from-white/75 to-teal-50/40 shadow-soft-md dark:border-teal-700/35 dark:from-slate-800/70 dark:to-teal-950/20"
                    : disabled
                      ? "cursor-not-allowed border border-stone-200/25 bg-white/20 text-healing-muted/50 shadow-none grayscale-[0.15] dark:border-white/5 dark:bg-slate-900/22"
                      : "border-white/40 bg-white/38 hover:border-teal-200/35 hover:bg-white/50 dark:border-white/10 dark:bg-slate-900/38 dark:hover:bg-slate-800/45"
                }`}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-['Inter',sans-serif] text-lg font-medium tabular-nums text-healing-text/95">
                    {m.abbr}
                  </span>
                  <span className="text-sm font-medium text-healing-text">{m.title}</span>
                  {defenseTag ? (
                    <span
                      className={`ml-auto rounded-full px-2 py-0.5 text-[10px] font-medium tracking-wide ${
                        m.defenseRole === "live"
                          ? "border border-emerald-200/55 bg-emerald-50/90 text-emerald-900/85 dark:border-emerald-800/40 dark:bg-emerald-950/35 dark:text-emerald-100/85"
                          : "border border-amber-200/50 bg-amber-50/85 text-amber-900/80 dark:border-amber-800/35 dark:bg-amber-950/30 dark:text-amber-100/80"
                      }`}
                    >
                      {defenseTag}
                    </span>
                  ) : null}
                </div>
                <p className="mt-2 text-xs leading-relaxed text-healing-muted">{m.desc}</p>
                {disabledReason ? (
                  <p className="mt-2 text-[11px] leading-relaxed text-amber-900/65 dark:text-amber-100/55">
                    不可用：{disabledReason}
                  </p>
                ) : null}
              </button>
            );
          })}
        </div>
      </GlassCard>

      {/* 4. 实验参数 */}
      <GlassCard className="!p-6 md:!p-8">
        <h2 className="text-sm font-medium text-healing-text">实验参数</h2>
        <p className="mt-1.5 text-xs text-healing-muted">交叉验证与可复现性设置。</p>

        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <label className="block">
            <span className="text-xs font-medium text-healing-muted">K-fold 折数</span>
            <input
              type="number"
              min={2}
              max={20}
              value={cfg.cvFolds}
              onChange={(e) =>
                patch({
                  cvFolds: Math.min(20, Math.max(2, Number(e.target.value) || defaultExperimentConfig.cvFolds)),
                })
              }
              className={`mt-1.5 ${inputClass} max-w-[8rem] tabular-nums`}
            />
            <span className="mt-1 block text-[11px] text-healing-muted/90">默认 5 折，常用且计算量适中</span>
          </label>

          <label className="block">
            <span className="text-xs font-medium text-healing-muted">随机种子</span>
            <input
              type="text"
              inputMode="numeric"
              value={cfg.seed}
              onChange={(e) => patch({ seed: e.target.value.replace(/\D/g, "") })}
              placeholder="42"
              className={`mt-1.5 ${inputClass} tabular-nums`}
            />
          </label>

          <div className="sm:col-span-2 lg:col-span-1">
            <label
              className={`flex items-start gap-3 rounded-xl bg-white/35 px-3 py-3 dark:bg-slate-800/35 ${
                stabilityAllowed ? "cursor-pointer" : "cursor-not-allowed opacity-70"
              }`}
              aria-disabled={!stabilityAllowed}
              title={stabilityAllowed ? "" : "稳定性重复实验仅支持 NB / RF"}
            >
              <input
                type="checkbox"
                checked={!!cfg.repeatedExperiments}
                onChange={(e) => patch({ repeatedExperiments: e.target.checked })}
                disabled={!stabilityAllowed}
                className="mt-0.5 h-4 w-4 rounded border-teal-300/50 text-teal-600/80 focus:ring-teal-300/35"
              />
              <span>
                <span className="block text-sm font-medium text-healing-text">多次重复实验</span>
                <span className="mt-0.5 block text-xs leading-relaxed text-healing-muted">
                  对应后端 stability_enabled（仅朴素贝叶斯 / 随机森林时有效）。
                </span>
              </span>
            </label>
          </div>
        </div>

        {cfg.repeatedExperiments && stabilityAllowed && (
          <label className="mt-5 block max-w-xl">
            <span className="text-xs text-healing-muted">额外随机种子（逗号分隔）</span>
            <input
              type="text"
              value={cfg.extraSeeds ?? ""}
              onChange={(e) => patch({ extraSeeds: e.target.value })}
              placeholder="52, 62, 72, 82"
              className={`mt-1.5 ${inputClass}`}
            />
          </label>
        )}

        <label className="mt-5 inline-flex cursor-pointer items-center gap-2.5">
          <input
            type="checkbox"
            checked={cfg.cvShuffle !== false}
            onChange={(e) => patch({ cvShuffle: e.target.checked })}
            className="h-4 w-4 rounded border-teal-300/50 text-teal-600/80 focus:ring-teal-300/35"
          />
          <span className="text-sm text-healing-muted">分层划分前打乱样本顺序</span>
        </label>
      </GlassCard>

      {/* 主操作：柔和蓝绿渐变；下方为当前组合的答辩场景动态提示 */}
      <div className="flex flex-col items-center gap-4 pt-2">
        <div
          className={`w-full max-w-xl rounded-2xl border px-4 py-3 text-left text-sm leading-relaxed shadow-soft ${
            defenseSummary.variant === "live"
              ? "border-emerald-200/50 bg-emerald-50/70 text-emerald-950/90 dark:border-emerald-800/35 dark:bg-emerald-950/25 dark:text-emerald-50/90"
              : defenseSummary.variant === "preload"
                ? "border-amber-200/45 bg-amber-50/75 text-amber-950/88 dark:border-amber-800/30 dark:bg-amber-950/25 dark:text-amber-50/88"
                : "border-stone-200/50 bg-stone-50/80 text-stone-800/90 dark:border-stone-600/30 dark:bg-stone-900/35 dark:text-stone-200/85"
          }`}
          role="status"
        >
          <p className="font-medium">{defenseSummary.title}</p>
          <p className="mt-1.5 text-[13px] opacity-95">{defenseSummary.detail}</p>
        </div>
        <button
          type="button"
          onClick={handleStart}
          disabled={running || !comboValid}
          className="interaction-btn min-w-[220px] rounded-2xl bg-gradient-to-r from-teal-200/80 via-cyan-200/70 to-emerald-200/65 px-10 py-3.5 text-sm font-medium text-healing-text/95 shadow-soft hover:shadow-soft-md active:scale-[0.99] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-200/40 disabled:cursor-not-allowed disabled:opacity-60 dark:from-teal-900/50 dark:via-cyan-900/35 dark:to-emerald-900/40 dark:text-stone-100 dark:focus-visible:ring-teal-500/20"
        >
          {running ? "实验运行中，请稍候…" : "开始实验"}
        </button>
        {!comboValid && (
          <p className="max-w-xl text-center text-[11px] leading-relaxed text-amber-900/70 dark:text-amber-100/65">
            当前组合不可运行：BERT 特征仅支持 BERT 模型；其余模型请使用 TF-IDF 特征。
          </p>
        )}
        {comboValid && comboMeta?.note ? (
          <p className="max-w-xl text-center text-[11px] leading-relaxed text-healing-muted/90">
            {comboMeta.note}
          </p>
        ) : null}
        <p className="max-w-md text-center text-[11px] leading-relaxed text-healing-muted">
          将调用{" "}
          <code className="rounded bg-white/40 px-1 dark:bg-slate-800/60">POST /api/run-experiment</code>{" "}
          执行 <code className="rounded bg-white/40 px-1 dark:bg-slate-800/60">psych_text_cls_system/run.py</code>
          ；深度模型与 BERT 特征可能耗时较长，请结合上方提示预留时间。
        </p>
        <Link
          to="/analysis"
          className="text-sm font-medium text-healing-sky/80 transition-colors duration-500 hover:text-healing-text dark:text-healing-sky/55"
        >
          返回数据分析 →
        </Link>
      </div>

      {errorMsg && (
        <p
          className="rounded-xl border border-red-200/50 bg-red-50/80 px-4 py-3 text-center text-sm text-red-900/90 dark:border-red-900/40 dark:bg-red-950/30 dark:text-red-100/90"
          role="alert"
        >
          {errorMsg}
        </p>
      )}

      <p className="pt-2 text-center text-[11px] leading-relaxed text-healing-muted/85">
        系统会根据当前特征类型自动限制可运行模型，以避免无效实验组合。
      </p>
    </div>
  );
}
