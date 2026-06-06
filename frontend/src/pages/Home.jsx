import GlassCard from "../components/GlassCard.jsx";
import DashboardHome from "../components/DashboardHome.jsx";

export default function Home() {
  return (
    <div className="space-y-12">
      <DashboardHome />

      {/* 中文说明：底部提示也做成更“浮岛”的感觉，但不加 tilt，避免阅读晃动 */}
      <GlassCard className="!p-6 ring-1 ring-white/40 shadow-soft-md dark:ring-white/5">
        <p className="text-center text-sm leading-relaxed text-healing-muted">
          实验与图表可随时反复查看；若感到视觉疲劳，不妨稍作休息，再回来继续。
        </p>
      </GlassCard>
    </div>
  );
}
