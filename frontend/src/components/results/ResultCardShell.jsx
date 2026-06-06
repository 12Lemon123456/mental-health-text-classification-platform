import GlassCard from "../GlassCard.jsx";

/**
 * 结果页统一卡片壳：大圆角、顶栏渐变标题区 + 正文槽位（疗愈极简 · 与指标表卡片同构）
 */
export default function ResultCardShell({
  eyebrow,
  title,
  subtitle,
  children,
  bodyClassName = "px-6 py-6 md:px-8 md:py-7",
  className = "",
}) {
  return (
    <GlassCard
      className={`!p-0 overflow-hidden rounded-[24px] border-teal-100/50 bg-white/60 shadow-soft-md backdrop-blur-lg dark:border-white/10 dark:bg-slate-900/38 dark:shadow-black/15 ${className}`}
    >
      <div className="border-b border-teal-100/60 bg-gradient-to-r from-teal-50/45 via-cyan-50/28 to-teal-50/38 px-6 py-5 dark:border-white/10 dark:from-slate-800/55 dark:via-slate-800/42 dark:to-slate-800/52">
        {eyebrow ? (
          <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-teal-700/55 dark:text-teal-300/42">
            {eyebrow}
          </p>
        ) : null}
        <h2 className={`text-lg font-medium tracking-tight text-healing-text ${eyebrow ? "mt-2" : ""}`}>
          {title}
        </h2>
        {subtitle ? (
          <p className="mt-2 max-w-3xl text-[15px] leading-relaxed text-healing-muted">{subtitle}</p>
        ) : null}
      </div>
      <div className={bodyClassName}>{children}</div>
    </GlassCard>
  );
}
