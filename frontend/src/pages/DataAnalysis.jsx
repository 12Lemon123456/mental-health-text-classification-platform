import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import GlassCard from "../components/GlassCard.jsx";
import GradientButton from "../components/GradientButton.jsx";
import UploadZone from "../components/UploadZone.jsx";
import { loadExperimentConfig } from "../config/experimentStorage.js";

const MODEL_SHORT = {
  nb: "NB",
  rf: "RF",
  rnn: "RNN",
  bilstm: "BiLSTM",
  bert: "BERT",
};

export default function DataAnalysis() {
  const location = useLocation();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [experimentCfg, setExperimentCfg] = useState(() => loadExperimentConfig());

  const refreshConfig = useCallback(() => {
    setExperimentCfg(loadExperimentConfig());
  }, []);

  useEffect(() => {
    refreshConfig();
  }, [location.pathname, refreshConfig]);

  const run = () => {
    if (!text.trim()) {
      const el = document.getElementById("analysis-toast");
      if (el) {
        el.textContent = "可以先写下一小段话，我们会温柔地读。";
        el.removeAttribute("hidden");
        clearTimeout(el._t);
        el._t = setTimeout(() => el.setAttribute("hidden", ""), 4000);
      }
      return;
    }
    setBusy(true);
    setDone(false);
    setTimeout(() => {
      setBusy(false);
      setDone(true);
    }, 1800);
  };

  return (
    <div className="space-y-10">
      <header>
        <h1 className="text-2xl font-medium text-healing-text">数据分析</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-healing-muted">
          先确认实验参数与数据，再运行分析。我们会按您选择的特征与模型，温柔地处理文本。
        </p>
      </header>

      <GlassCard className="!p-6 md:!p-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-medium text-healing-text">实验参数</h2>
            <p className="mt-2 text-xs leading-relaxed text-healing-muted">
              完整选项在「实验配置」中设置，并保存在本机浏览器。
            </p>
          </div>
          <Link
            to="/experiment"
            className="interaction-btn inline-flex shrink-0 items-center justify-center rounded-2xl border border-white/50 bg-white/55 px-4 py-2.5 text-sm font-medium text-healing-text shadow-soft hover:bg-white/75 dark:border-white/12 dark:bg-slate-800/55 dark:hover:bg-slate-800/75"
          >
            打开实验配置
          </Link>
        </div>
        {experimentCfg && (
          <div className="mt-5 rounded-xl bg-white/40 px-3 py-2.5 text-xs leading-relaxed text-healing-muted dark:bg-slate-800/45">
            <span className="font-medium text-healing-text/90">当前配置摘要：</span>
            数据集 {experimentCfg.dataset === "sample" ? "示例" : "自定义"} · 特征{" "}
            {experimentCfg.feature === "tfidf" ? "TF-IDF" : "BERT"} · 模型 {MODEL_SHORT[experimentCfg.model] ?? experimentCfg.model} ·{" "}
            {experimentCfg.cvFolds} 折 · 种子 {experimentCfg.seed}
            {experimentCfg.repeatedExperiments ? " · 多次重复实验" : ""}
            {experimentCfg.extraSeeds?.trim()
              ? ` · 额外 ${experimentCfg.extraSeeds.replace(/\s/g, "")}`
              : ""}
          </div>
        )}
      </GlassCard>

      <UploadZone onText={(t) => setText(t)} />

      <div>
        <label htmlFor="ta" className="mb-2 block text-sm font-medium text-healing-muted">
          在这里写也可以
        </label>
        <textarea
          id="ta"
          rows={9}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="例如：最近睡得不太稳，心里总挂着一些事……"
          className="w-full rounded-2xl border border-white/55 bg-white/50 p-4 text-[15px] leading-relaxed text-healing-text shadow-soft backdrop-blur-md transition-all duration-500 placeholder:text-healing-muted/65 focus:border-healing-mint/50 focus:outline-none focus:ring-2 focus:ring-healing-sky/25 dark:border-white/10 dark:bg-slate-900/40 dark:focus:border-healing-sky/35 dark:focus:ring-healing-sky/20"
        />
      </div>

      <GlassCard className="space-y-4 !py-6">
        <div className="flex flex-wrap items-center justify-end gap-3">
          <GradientButton onClick={run} disabled={busy || !text.trim()}>
            {busy ? "正在温柔地分析中…" : "开始温柔分析"}
          </GradientButton>
        </div>
      </GlassCard>

      <p
        id="analysis-toast"
        role="status"
        hidden
        className="rounded-xl border border-healing-warn/30 bg-healing-warn/10 px-4 py-3 text-center text-sm font-medium text-healing-muted"
      />

      {busy && (
        <p className="text-center text-sm font-medium text-healing-muted" role="status">
          正在温柔地分析中，请稍等片刻……
        </p>
      )}

      {done && (
        <GlassCard className="border-healing-mint/35 bg-gradient-to-br from-white/75 to-healing-mint/15 dark:border-healing-sky/25 dark:from-slate-900/65 dark:to-healing-mint/10">
          <p className="text-sm font-medium text-healing-text">已经轻轻读完了</p>
          <p className="mt-2 text-sm leading-relaxed text-healing-muted">
            演示环境暂未连接真实训练。接入后端后，将按上述参数返回分类结果与指标。
          </p>
        </GlassCard>
      )}
    </div>
  );
}
