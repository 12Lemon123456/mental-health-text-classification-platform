import { boxStats } from "../utils/boxStats.js";

const MODEL_IDS = ["nb", "rf", "rnn", "bilstm", "bert"];

/**
 * 多种子指标分布箱线图（SVG，蓝绿色系、无高对比红）
 */
export default function StabilityBoxPlot({
  seedRows,
  valueKey = "macroF1",
  modelIds = MODEL_IDS,
  shortNames = {},
  title = "分布（箱线图）",
  description = "基于各随机种子上的 Macro-F1，展示中位数与四分位距。",
}) {
  const W = 640;
  const H = 220;
  const padL = 52;
  const padR = 16;
  const padT = 12;
  const padB = 28;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const boxes = modelIds.map((id) => {
    const vals = seedRows.map((row) => row[id]);
    return { id, label: shortNames[id] ?? id, ...boxStats(vals) };
  });

  const allVals = boxes.flatMap((b) => [b.min, b.max]);
  const yMin = Math.min(...allVals) - 0.02;
  const yMax = Math.max(...allVals) + 0.02;
  const yScale = (v) => padT + plotH - ((v - yMin) / (yMax - yMin || 1)) * plotH;

  const n = boxes.length;
  const slotW = plotW / n;
  const bw = slotW * 0.62;
  const xCenter = (i) => padL + i * slotW + slotW / 2;
  const x0 = (i) => xCenter(i) - bw / 2;

  const stroke = "rgba(45, 120, 130, 0.45)";
  const fillBox = "rgba(129, 199, 192, 0.35)";
  const fillMedian = "rgba(56, 130, 126, 0.55)";
  const whisker = "rgba(72, 140, 145, 0.65)";

  return (
    <div className="space-y-3">
      <div>
        <h3 className="text-base font-medium text-healing-text">{title}</h3>
        <p className="mt-1 text-xs leading-relaxed text-healing-muted">{description}</p>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-white/45 bg-gradient-to-b from-white/50 to-teal-50/20 p-4 dark:border-white/10 dark:from-slate-900/40 dark:to-slate-900/25">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="mx-auto h-auto w-full max-w-3xl"
          role="img"
          aria-label="多种子指标箱线图"
        >
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const v = yMin + t * (yMax - yMin);
            const y = yScale(v);
            return (
              <g key={t}>
                <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="rgba(100,120,120,0.12)" strokeDasharray="4 4" />
                <text x={padL - 6} y={y + 4} textAnchor="end" className="fill-healing-muted" style={{ fontSize: 10 }}>
                  {(v * 100).toFixed(0)}%
                </text>
              </g>
            );
          })}

          {boxes.map((b, i) => {
            const left = x0(i);
            const xc = xCenter(i);
            const yMinL = yScale(b.min);
            const yQ1 = yScale(b.q1);
            const yMed = yScale(b.median);
            const yQ3 = yScale(b.q3);
            const yMaxL = yScale(b.max);
            const boxTop = Math.min(yQ1, yQ3);
            const boxH = Math.abs(yQ3 - yQ1) || 2;

            return (
              <g key={b.id}>
                <line x1={xc} x2={xc} y1={yMinL} y2={yQ1} stroke={whisker} strokeWidth={1.5} />
                <line x1={xc} x2={xc} y1={yQ3} y2={yMaxL} stroke={whisker} strokeWidth={1.5} />
                <line x1={left + bw * 0.2} x2={left + bw * 0.8} y1={yMinL} y2={yMinL} stroke={whisker} strokeWidth={1.5} />
                <line x1={left + bw * 0.2} x2={left + bw * 0.8} y1={yMaxL} y2={yMaxL} stroke={whisker} strokeWidth={1.5} />
                <rect
                  x={left}
                  y={boxTop}
                  width={bw}
                  height={boxH}
                  rx={4}
                  fill={fillBox}
                  stroke={stroke}
                  strokeWidth={1}
                />
                <line x1={left} x2={left + bw} y1={yMed} y2={yMed} stroke={fillMedian} strokeWidth={2.5} />
                <text
                  x={xc}
                  y={H - 6}
                  textAnchor="middle"
                  className="fill-healing-text"
                  style={{ fontSize: 11, fontWeight: 500 }}
                >
                  {b.label}
                </text>
              </g>
            );
          })}
        </svg>
        <p className="mt-2 text-center text-[11px] text-healing-muted">
          横轴为模型；须线示 min/max，箱内为 Q1–Q3，粗线为 median（指标：{valueKey === "macroF1" ? "Macro-F1" : valueKey}）
        </p>
      </div>
    </div>
  );
}
