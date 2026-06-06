/**
 * 易混淆类别对：Top-K，展示「A vs B」式对照
 */
export default function ConfusablePairsTable({
  pairs,
  title = "易混淆类别分析",
  showHeader = true,
}) {
  return (
    <div className="space-y-3">
      {showHeader ? (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-lg font-medium text-healing-text">{title}</h2>
          <p className="text-xs text-healing-muted">
            按「在真实类中被错分为另一类」占该真实类样本的比例排序（演示数据）
          </p>
        </div>
      ) : (
        <p className="text-xs leading-relaxed text-healing-muted">
          按「在真实类中被错分为另一类」占该真实类样本的比例排序（演示数据）
        </p>
      )}
      <div className="overflow-hidden rounded-2xl border border-teal-100/70 bg-white/40 dark:border-white/10 dark:bg-slate-900/40">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-teal-100/60 bg-teal-50/40 text-xs font-medium text-healing-muted dark:border-white/10 dark:bg-slate-800/50">
              <th className="px-4 py-3">排名</th>
              <th className="px-4 py-3">易混淆对（真实 vs 预测）</th>
              <th className="px-4 py-3 text-right">错分数</th>
              <th className="px-4 py-3 text-right">占真实类比例</th>
            </tr>
          </thead>
          <tbody>
            {pairs.map((p, idx) => (
              <tr
                key={`${p.trueIndex}-${p.predIndex}-${idx}`}
                className="border-b border-white/40 transition-colors hover:bg-teal-50/30 dark:border-white/5 dark:hover:bg-slate-800/35"
              >
                <td className="px-4 py-3 tabular-nums text-healing-muted">{idx + 1}</td>
                <td className="px-4 py-3">
                  <span className="font-medium text-healing-text">{p.pairLabel ?? `${p.trueLabel} vs ${p.predLabel}`}</span>
                  <span className="mt-0.5 block text-[11px] text-healing-muted/90">
                    真实「{p.trueLabel}」→ 预测「{p.predLabel}」
                  </span>
                </td>
                <td className="px-4 py-3 text-right tabular-nums text-healing-text/90">{p.count}</td>
                <td className="px-4 py-3 text-right tabular-nums font-medium text-healing-text/95">
                  {(p.rate * 100).toFixed(1)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
