import ImmersiveCard from "./immersive/ImmersiveCard.jsx";

/**
 * 毛玻璃卡片（升级版）：保持原配色 + 增加轻 3D 空间感
 *
 * - 默认依然是“稳”的：hover 仅轻抬升，不强制倾斜
 * - 当页面需要更沉浸时，可传入 `tilt` 开启轻微视差倾斜
 */
export default function GlassCard({ children, className = "", tilt = false }) {
  return (
    <ImmersiveCard
      enableTilt={tilt}
      className={`rounded-2xl border border-white/55 bg-white/55 p-6 shadow-soft backdrop-blur-lg transition-[box-shadow] duration-300 ease-out hover:shadow-soft-lg dark:border-white/10 dark:bg-slate-900/40 dark:shadow-black/20 dark:hover:shadow-[0_14px_44px_rgba(0,0,0,0.32)] ${className}`}
    >
      {children}
    </ImmersiveCard>
  );
}
