import { useMemo } from "react";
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
import {
  stabilityAccuracyBySeed,
  stabilityMacroF1BySeed,
  modelPerformance,
  meanStd,
  formatMeanStd,
} from "../data/demoEvaluation.js";

const MODEL_IDS = ["nb", "rf", "rnn", "bilstm", "bert"];

const LINE_STYLES = {
  nb: { stroke: "rgba(137, 194, 217, 0.9)", dot: "rgba(137, 194, 217, 0.55)" },
  rf: { stroke: "rgba(168, 218, 220, 0.95)", dot: "rgba(168, 218, 220, 0.6)" },
  rnn: { stroke: "rgba(205, 180, 219, 0.85)", dot: "rgba(205, 180, 219, 0.5)" },
  bilstm: { stroke: "rgba(129, 178, 154, 0.9)", dot: "rgba(129, 178, 154, 0.55)" },
  bert: { stroke: "rgba(107, 142, 159, 0.88)", dot: "rgba(107, 142, 159, 0.5)" },
};

const axisStyle = { fill: "#6e7876", fontSize: 11 };
const gridColor = "rgba(61, 74, 72, 0.05)";

function shortName(id) {
  return modelPerformance.find((m) => m.id === id)?.short ?? id;
}

export default function Stability() {
  const accSummaries = useMemo(() => {
    return MODEL_IDS.map((id) => {
      const vals = stabilityAccuracyBySeed.map((row) => row[id]);
      const { mean, std } = meanStd(vals);
      return { id, short: shortName(id), mean, std };
    });
  }, []);

  const f1Summaries = useMemo(() => {
    return MODEL_IDS.map((id) => {
      const vals = stabilityMacroF1BySeed.map((row) => row[id]);
      const { mean, std } = meanStd(vals);
      return { id, short: shortName(id), mean, std };
    });
  }, []);

  const overallAcc = useMemo(() => meanStd(stabilityAccuracyBySeed.flatMap((r) => MODEL_IDS.map((id) => r[id]))), []);
  const overallF1 = useMemo(() => meanStd(stabilityMacroF1BySeed.flatMap((r) => MODEL_IDS.map((id) => r[id]))), []);

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-medium text-healing-text">稳定性分析</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-healing-muted">
          在多个随机种子下重复实验，观察指标波动。曲线展示各模型随种子的变化；卡片为种子维度上的{" "}
          <span className="font-medium text-healing-text/90">Mean ± Std</span>。
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-3">
        <GlassCard className="!p-5 text-center">
          <p className="text-xs text-healing-muted">Accuracy（全体模型·全体种子）</p>
          <p className="mt-2 font-['Inter',sans-serif] text-lg font-medium tabular-nums text-healing-text">
            {formatMeanStd(overallAcc.mean, overallAcc.std)}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-healing-muted/90">粗略总波动，仅作参考</p>
        </GlassCard>
        <GlassCard className="!p-5 text-center">
          <p className="text-xs text-healing-muted">Macro-F1（全体模型·全体种子）</p>
          <p className="mt-2 font-['Inter',sans-serif] text-lg font-medium tabular-nums text-healing-text">
            {formatMeanStd(overallF1.mean, overallF1.std)}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-healing-muted/90">跨模型汇总，非单一模型指标</p>
        </GlassCard>
        <GlassCard className="!p-5 text-center">
          <p className="text-xs text-healing-muted">解读提示</p>
          <p className="mt-2 text-sm font-medium leading-relaxed text-healing-text">
            Std 越小通常表示对随机种子越不敏感
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-healing-muted/90">仍需结合具体任务与验证集规模</p>
        </GlassCard>
      </div>

      <GlassCard className="!p-6">
        <h2 className="text-lg font-medium text-healing-text">各模型在不同种子下的 Accuracy</h2>
        <p className="mt-1 text-xs text-healing-muted">横轴为随机种子；每条线为一种模型</p>
        <div className="mt-6 h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={stabilityAccuracyBySeed} margin={{ top: 8, right: 16, left: 4, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
              <XAxis
                dataKey="seed"
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                tickFormatter={(s) => `seed ${s}`}
              />
              <YAxis
                domain={[0.55, 0.88]}
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: "12px",
                  border: "1px solid rgba(255,255,255,0.8)",
                  background: "rgba(255,255,255,0.92)",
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
                  name={shortName(id)}
                  stroke={LINE_STYLES[id].stroke}
                  strokeWidth={2}
                  dot={{ r: 3, fill: "rgba(255,255,255,0.9)", strokeWidth: 1, stroke: LINE_STYLES[id].dot }}
                  activeDot={{ r: 5 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>

      <GlassCard className="!p-6">
        <h2 className="text-lg font-medium text-healing-text">各模型在不同种子下的 Macro-F1</h2>
        <div className="mt-6 h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={stabilityMacroF1BySeed} margin={{ top: 8, right: 16, left: 4, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
              <XAxis
                dataKey="seed"
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                tickFormatter={(s) => `${s}`}
              />
              <YAxis
                domain={[0.5, 0.82]}
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: "12px",
                  border: "1px solid rgba(255,255,255,0.8)",
                  background: "rgba(255,255,255,0.92)",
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
                  name={shortName(id)}
                  stroke={LINE_STYLES[id].stroke}
                  strokeWidth={2}
                  strokeDasharray={id === "bert" ? "6 4" : undefined}
                  dot={{ r: 3, fill: "rgba(255,255,255,0.9)", strokeWidth: 1, stroke: LINE_STYLES[id].dot }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>

      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard className="!p-0 overflow-hidden">
          <div className="border-b border-white/45 bg-white/35 px-5 py-3 dark:border-white/10 dark:bg-slate-800/40">
            <h3 className="text-base font-medium text-healing-text">按种子聚合 · Accuracy</h3>
            <p className="text-xs text-healing-muted">每个模型在 {stabilityAccuracyBySeed.length} 个种子上的 Mean ± Std</p>
          </div>
          <ul className="divide-y divide-white/35 dark:divide-white/10">
            {accSummaries.map((s) => (
              <li key={s.id} className="flex items-center justify-between gap-3 px-5 py-3 text-sm">
                <span className="font-medium text-healing-text">{s.short}</span>
                <span className="tabular-nums text-healing-text/90">{formatMeanStd(s.mean, s.std)}</span>
              </li>
            ))}
          </ul>
        </GlassCard>
        <GlassCard className="!p-0 overflow-hidden">
          <div className="border-b border-white/45 bg-white/35 px-5 py-3 dark:border-white/10 dark:bg-slate-800/40">
            <h3 className="text-base font-medium text-healing-text">按种子聚合 · Macro-F1</h3>
            <p className="text-xs text-healing-muted">同上，指标为 Macro-F1</p>
          </div>
          <ul className="divide-y divide-white/35 dark:divide-white/10">
            {f1Summaries.map((s) => (
              <li key={s.id} className="flex items-center justify-between gap-3 px-5 py-3 text-sm">
                <span className="font-medium text-healing-text">{s.short}</span>
                <span className="tabular-nums text-healing-text/90">{formatMeanStd(s.mean, s.std)}</span>
              </li>
            ))}
          </ul>
        </GlassCard>
      </div>
    </div>
  );
}
