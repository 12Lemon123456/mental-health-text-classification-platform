import { useExperimentServiceHealth } from "../hooks/useExperimentServiceHealth.js";

/**
 * 顶部柔和状态条：实验服务是否可达（GET /api/health）。
 * 疗愈向：低对比、圆角、浅色底，不抢主内容视觉焦点。
 */
export default function ExperimentServiceStatusBar() {
  const { connected, checking, recheck } = useExperimentServiceHealth();

  if (checking && connected === null) {
    return (
      <div
        className="mb-6 rounded-2xl border border-white/50 bg-white/40 px-4 py-2.5 text-center text-sm text-healing-muted shadow-soft backdrop-blur-sm dark:border-white/10 dark:bg-slate-800/40 dark:text-stone-400"
        role="status"
        aria-live="polite"
      >
        正在连接实验服务…
      </div>
    );
  }

  if (connected) {
    return (
      <div
        className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-teal-200/40 bg-gradient-to-r from-teal-50/90 via-cyan-50/50 to-emerald-50/70 px-4 py-2.5 text-sm text-teal-900/85 shadow-soft dark:border-teal-800/30 dark:from-teal-950/40 dark:via-slate-800/50 dark:to-emerald-950/30 dark:text-teal-100/90"
        role="status"
        aria-live="polite"
      >
        <span className="font-medium">实验服务已连接</span>
        <button
          type="button"
          onClick={() => recheck()}
          className="text-xs text-teal-700/70 underline decoration-teal-300/60 underline-offset-2 hover:text-teal-900 dark:text-teal-300/70 dark:hover:text-teal-100"
        >
          刷新状态
        </button>
      </div>
    );
  }

  return (
    <div
      className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-stone-200/50 bg-stone-50/80 px-4 py-2.5 text-sm text-stone-600/95 shadow-soft dark:border-stone-600/25 dark:bg-stone-900/35 dark:text-stone-300/90"
      role="status"
      aria-live="polite"
    >
      <span>实验服务未连接，当前仅为演示模式</span>
      <button
        type="button"
        onClick={() => recheck()}
        className="text-xs text-healing-sky/80 underline decoration-healing-sky/40 underline-offset-2 hover:text-healing-text dark:text-healing-sky/60"
      >
        重试检测
      </button>
    </div>
  );
}
