/**
 * 混淆矩阵热力图：低饱和蓝绿色渐变，数值加粗以保证清晰
 * @param {{ showHeader?: boolean }} props.showHeader 为 false 时仅渲染表格（标题由外层 ResultCardShell 承担）
 */
export default function ConfusionMatrixHeatmap({ labels, matrix, title = "混淆矩阵", showHeader = true }) {
  const flat = matrix.flat();
  const maxVal = Math.max(...flat, 1);

  /** 对角线：偏 mint-teal；非对角：偏 cyan，均不使用红/高对比色 */
  const cellStyle = (i, j, cell) => {
    const t = cell / maxVal;
    if (i === j) {
      const a = 0.18 + t * 0.55;
      return {
        background: `linear-gradient(145deg, 
          hsla(168, 42%, 94%, ${0.85 + t * 0.1}) 0%, 
          hsla(172, 38%, ${78 - t * 28}%, ${a}) 100%)`,
      };
    }
    const a = 0.12 + t * 0.48;
    return {
      background: `linear-gradient(145deg, 
        hsla(188, 35%, 96%, 0.92) 0%, 
        hsla(185, 36%, ${82 - t * 32}%, ${a}) 100%)`,
    };
  };

  return (
    <div className="space-y-3">
      {showHeader ? (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-lg font-medium text-healing-text">{title}</h2>
          <p className="text-xs text-healing-muted">单元格为样本计数；蓝绿色深浅表示相对大小（非诊断依据）</p>
        </div>
      ) : (
        <p className="text-xs leading-relaxed text-healing-muted">
          单元格为样本计数；蓝绿色深浅表示相对大小（仅供科研展示，非诊断依据）
        </p>
      )}
      <div className="overflow-x-auto rounded-2xl border border-teal-100/80 bg-gradient-to-br from-white/60 via-teal-50/30 to-cyan-50/25 p-4 dark:border-white/10 dark:from-slate-900/50 dark:via-slate-900/35 dark:to-slate-900/40">
        <table className="w-full min-w-[360px] border-collapse text-center text-sm">
          <thead>
            <tr>
              <th className="border border-teal-100/60 bg-white/50 px-2 py-2.5 text-xs font-medium text-healing-muted dark:border-white/10 dark:bg-slate-800/50">
                真实 \ 预测
              </th>
              {labels.map((lb) => (
                <th
                  key={lb}
                  className="max-w-[6rem] border border-teal-100/60 bg-white/40 px-1.5 py-2.5 text-[11px] font-medium leading-tight text-healing-text dark:border-white/10 dark:bg-slate-800/40 sm:text-xs"
                >
                  {lb}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={labels[i]}>
                <th className="border border-teal-100/60 bg-white/40 px-2 py-2.5 text-left text-[11px] font-medium text-healing-text dark:border-white/10 dark:bg-slate-800/40 sm:text-xs">
                  {labels[i]}
                </th>
                {row.map((cell, j) => (
                  <td
                    key={`${i}-${j}`}
                    className="border border-teal-50/80 px-2 py-3 font-semibold tabular-nums text-slate-800 dark:border-white/10 dark:text-stone-100"
                    style={cellStyle(i, j, cell)}
                    title={`真实 ${labels[i]} → 预测 ${labels[j]}：${cell}`}
                  >
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
