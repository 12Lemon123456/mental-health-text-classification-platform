import { useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ErrorBar,
} from "recharts";
import GlassCard from "../components/GlassCard.jsx";
import { modelPerformance, formatMeanStd } from "../data/demoEvaluation.js";

const METRICS = [
  { key: "accuracy", label: "Accuracy" },
  { key: "macroF1", label: "Macro-F1" },
  { key: "weightedF1", label: "Weighted-F1" },
];

const axisStyle = { fill: "#6e7876", fontSize: 11 };
const gridColor = "rgba(61, 74, 72, 0.05)";
const barFill = "rgba(168, 218, 220, 0.65)";
const errStroke = "rgba(137, 194, 217, 0.55)";

export default function ModelCompare() {
  const [metricKey, setMetricKey] = useState("macroF1");

  const chartData = useMemo(() => {
    return modelPerformance.map((m) => {
      const block = m[metricKey];
      return {
        short: m.short,
        name: m.name,
        mean: block.mean,
        std: block.std,
      };
    });
  }, [metricKey]);

  const metricLabel = METRICS.find((x) => x.key === metricKey)?.label ?? "";

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-medium text-healing-text">模型性能对比</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-healing-muted">
          以下为 K 折交叉验证汇总：<span className="font-medium text-healing-text/90">Mean ± Std</span>
          。接入后端后可直接替换为真实实验输出。
        </p>
      </header>

      <GlassCard className="!p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-lg font-medium text-healing-text">指标选择</h2>
            <p className="mt-1 text-xs text-healing-muted">柱状高度为均值，误差线为标准差（对称）</p>
          </div>
          <div
            className="flex flex-wrap gap-2"
            role="radiogroup"
            aria-label="选择评价指标"
          >
            {METRICS.map(({ key, label }) => (
              <button
                key={key}
                type="button"
                role="radio"
                aria-checked={metricKey === key}
                onClick={() => setMetricKey(key)}
                className={`interaction-btn rounded-2xl border px-4 py-2 text-sm font-medium ${
                  metricKey === key
                    ? "border-healing-mint/45 bg-white/70 text-healing-text shadow-soft dark:border-healing-sky/30 dark:bg-slate-800/65"
                    : "border-white/40 bg-white/35 text-healing-muted hover:border-white/55 dark:border-white/10 dark:bg-slate-900/35"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-8 h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 12, left: 4, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
              <XAxis dataKey="short" tick={axisStyle} axisLine={false} tickLine={false} />
              <YAxis
                domain={[0, 1]}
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
                formatter={(value, _name, props) => {
                  const p = props?.payload;
                  if (!p) return [value, ""];
                  return [`${formatMeanStd(p.mean, p.std)}（${metricLabel}）`, p.name];
                }}
                labelFormatter={(_, payload) => payload?.[0]?.payload?.name ?? ""}
              />
              <Bar dataKey="mean" name={metricLabel} fill={barFill} radius={[10, 10, 0, 0]} maxBarSize={48}>
                <ErrorBar dataKey="std" width={4} stroke={errStroke} strokeWidth={1.5} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>

      <GlassCard className="!p-0 overflow-hidden">
        <div className="border-b border-white/45 bg-white/35 px-5 py-4 dark:border-white/10 dark:bg-slate-800/40">
          <h2 className="text-base font-medium text-healing-text">详细数值（Mean ± Std）</h2>
          <p className="mt-1 text-xs text-healing-muted">与上图同源数据，便于复制到论文或报告表格</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-sm">
            <thead>
              <tr className="border-b border-white/45 text-xs font-medium text-healing-muted dark:border-white/10">
                <th className="px-5 py-3">模型</th>
                <th className="px-5 py-3">Accuracy</th>
                <th className="px-5 py-3">Macro-F1</th>
                <th className="px-5 py-3">Weighted-F1</th>
              </tr>
            </thead>
            <tbody>
              {modelPerformance.map((m) => (
                <tr
                  key={m.id}
                  className="border-b border-white/35 transition-colors hover:bg-white/40 dark:border-white/5 dark:hover:bg-slate-800/35"
                >
                  <td className="px-5 py-3.5 font-medium text-healing-text">
                    {m.short}
                    <span className="ml-2 text-xs font-normal text-healing-muted">{m.name}</span>
                  </td>
                  <td className="px-5 py-3.5 tabular-nums text-healing-text/90">
                    {formatMeanStd(m.accuracy.mean, m.accuracy.std)}
                  </td>
                  <td className="px-5 py-3.5 tabular-nums text-healing-text/90">
                    {formatMeanStd(m.macroF1.mean, m.macroF1.std)}
                  </td>
                  <td className="px-5 py-3.5 tabular-nums text-healing-text/90">
                    {formatMeanStd(m.weightedF1.mean, m.weightedF1.std)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
