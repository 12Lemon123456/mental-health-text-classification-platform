import { Link } from "react-router-dom";
import GlassCard from "./GlassCard.jsx";
import ImmersiveCard from "./immersive/ImmersiveCard.jsx";

/**
 * 首页 Dashboard：温和欢迎语 + 三块玻璃拟态信息卡
 * 数据可通过 props 接入后端；以下为演示默认值
 */
const defaultDataset = {
  name: "心理健康文本示例集",
  file: "sample.csv",
  samples: 30,
  labels: 5,
};

const defaultLatest = {
  model: "TF-IDF · 多项式朴素贝叶斯",
  metricLabel: "宏平均 F1（示意）",
  metricValue: "0.58 ± 0.03",
  note: "基于演示数据与交叉验证，仅供参考",
};

function SoftButtonLink({ to, children, className = "" }) {
  return (
    <Link
      to={to}
      className={`interaction-btn inline-flex items-center justify-center rounded-2xl bg-healing-sky/20 px-6 py-3 text-sm font-medium text-healing-text/90 shadow-soft hover:bg-healing-sky/30 hover:shadow-soft-md dark:bg-healing-sky/15 dark:text-stone-200 dark:hover:bg-healing-sky/28 ${className}`}
    >
      {children}
    </Link>
  );
}

export default function DashboardHome({
  welcomeTitle = "欢迎使用心理健康分析系统",
  welcomeSubtitle = "我们将帮助您更好地理解数据与模型表现；界面刻意柔和，便于长时间查看实验与结果。",
  dataset = defaultDataset,
  experimentCount = 8,
  latestResult = defaultLatest,
}) {
  return (
    <div className="space-y-10">
      {/* 顶部欢迎（沉浸式 Hero）：保持配色，增加柔光与空间层次，不影响阅读 */}
      <ImmersiveCard
        // 中文说明：Hero 面板不启用强 tilt（避免大段文字跟随晃动），只提供轻微 hover 抬升
        enableTilt={false}
        className="relative overflow-hidden rounded-[28px] border border-white/55 bg-white/45 px-6 py-7 shadow-soft-md backdrop-blur-xl dark:border-white/10 dark:bg-slate-900/38 md:px-8 md:py-8"
      >
        {/* 柔和发光层：低干扰，用来“拉开景深” */}
        <div aria-hidden="true" className="pointer-events-none absolute -left-16 -top-20 h-64 w-64 rounded-full bg-healing-sky/22 blur-3xl" />
        <div aria-hidden="true" className="pointer-events-none absolute -right-20 top-10 h-72 w-72 rounded-full bg-healing-lilac/18 blur-3xl" />
        <div aria-hidden="true" className="pointer-events-none absolute bottom-[-7rem] left-1/2 h-72 w-72 -translate-x-1/2 rounded-full bg-healing-mint/14 blur-3xl" />

        {/* 顶部轻高光带：提升“高级感”，但不更改主配色 */}
        <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 top-0 h-10 bg-gradient-to-b from-white/35 to-transparent dark:from-white/5" />

        <header className="relative space-y-4 text-center md:text-left">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-healing-muted/90">
            Dashboard · 概览
          </p>
          <h1 className="text-2xl font-medium leading-snug text-healing-text md:text-[1.75rem]">
            {welcomeTitle}
          </h1>
          <p className="mx-auto max-w-3xl text-[15px] leading-relaxed text-healing-muted md:mx-0">
            {welcomeSubtitle}
          </p>
          <p className="text-xs leading-relaxed text-healing-muted/85">
            本系统用于科研环境下的文本分类实验展示，不构成临床诊断依据。若您需要心理支持，请咨询专业机构。
          </p>
        </header>
      </ImmersiveCard>

      {/* 中间：三块玻璃拟态卡片 */}
      <div className="grid gap-5 md:grid-cols-3">
        {/* 中文说明：首页卡片开启轻微 tilt，提高“浮岛”空间感；强度保持很小以保证稳定 */}
        <GlassCard
          tilt
          className="dashboard-stat-card flex flex-col !p-6 ring-1 ring-white/40 shadow-soft-lg dark:ring-white/5 md:!p-7 md:-translate-y-1"
        >
          <p className="text-xs font-medium tracking-wide text-healing-muted">当前数据集</p>
          <p className="mt-3 text-base font-medium text-healing-text">{dataset.name}</p>
          <dl className="mt-4 space-y-2 text-sm text-healing-muted">
            <div className="flex justify-between gap-2 border-t border-white/30 pt-3 dark:border-white/10">
              <dt>文件</dt>
              <dd className="text-healing-text/85">{dataset.file}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>样本量</dt>
              <dd className="font-medium text-healing-text/90">{dataset.samples}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>类别数</dt>
              <dd className="font-medium text-healing-text/90">{dataset.labels}</dd>
            </div>
          </dl>
        </GlassCard>

        <GlassCard
          tilt
          className="dashboard-stat-card flex flex-col !p-6 ring-1 ring-white/40 shadow-soft-lg dark:ring-white/5 md:!p-7 md:translate-y-2"
        >
          <p className="text-xs font-medium tracking-wide text-healing-muted">已运行实验</p>
          <p className="mt-4 font-['Inter',sans-serif] text-4xl font-medium tabular-nums text-healing-text/95">
            {experimentCount}
          </p>
          <p className="mt-3 text-sm leading-relaxed text-healing-muted">
            含交叉验证与不同随机种子的记录次数（演示数值，接入后端后自动同步）。
          </p>
        </GlassCard>

        <GlassCard
          tilt
          className="dashboard-stat-card flex flex-col !p-6 ring-1 ring-white/40 shadow-soft-lg dark:ring-white/5 md:!p-7 md:-translate-y-1"
        >
          <p className="text-xs font-medium tracking-wide text-healing-muted">最新模型结果</p>
          <p className="mt-3 text-sm font-medium leading-snug text-healing-text">{latestResult.model}</p>
          <div className="mt-4 rounded-xl bg-white/35 px-3 py-3 dark:bg-slate-800/40">
            <p className="text-xs text-healing-muted">{latestResult.metricLabel}</p>
            <p className="mt-1 font-['Inter',sans-serif] text-lg font-medium tabular-nums text-healing-text/95">
              {latestResult.metricValue}
            </p>
          </div>
          <p className="mt-3 text-xs leading-relaxed text-healing-muted/95">{latestResult.note}</p>
        </GlassCard>
      </div>

      {/* 柔和操作区：无边框强对比，仅浅色填充 */}
      <div className="flex flex-col items-center justify-center gap-4 sm:flex-row sm:flex-wrap">
        <Link
          to="/analysis"
          className="interaction-btn inline-flex min-w-[200px] items-center justify-center rounded-2xl bg-gradient-to-r from-healing-sky/35 via-healing-mint/30 to-healing-lilac/25 px-8 py-3.5 text-sm font-medium text-healing-text/95 shadow-soft hover:shadow-soft-md dark:from-healing-sky/25 dark:via-healing-mint/20 dark:to-healing-lilac/20 dark:text-stone-100"
        >
          进入数据分析
        </Link>
        <SoftButtonLink to="/compare">性能对比</SoftButtonLink>
        <SoftButtonLink to="/stability">稳定性分析</SoftButtonLink>
        <SoftButtonLink to="/results">结果分析</SoftButtonLink>
      </div>
      <p className="text-center text-xs leading-relaxed text-healing-muted">
        结果分析页含{" "}
        <Link
          to="/results#confusion"
          className="underline decoration-healing-sky/40 underline-offset-2 hover:text-healing-text/90"
        >
          混淆矩阵
        </Link>
        与{" "}
        <Link
          to="/results#confusable"
          className="underline decoration-healing-sky/40 underline-offset-2 hover:text-healing-text/90"
        >
          易混淆类别分析
        </Link>
        （演示数据，锚点跳转）。
      </p>
    </div>
  );
}
