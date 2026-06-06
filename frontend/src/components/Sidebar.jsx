import { NavLink } from "react-router-dom";
import { useTheme } from "../context/ThemeContext.jsx";

const items = [
  { to: "/", label: "首页", end: true },
  { to: "/experiment", label: "实验配置" },
  { to: "/analysis", label: "数据分析" },
  { to: "/compare", label: "性能对比" },
  { to: "/stability", label: "稳定性分析" },
  { to: "/results", label: "结果分析" },
];

const linkClass = ({ isActive }) =>
  [
    "interaction-btn block rounded-2xl px-4 py-3 text-sm font-medium",
    "border border-white/45",
    isActive
      ? "border-healing-mint/40 bg-white/65 text-healing-text shadow-soft backdrop-blur-md dark:border-healing-sky/25 dark:bg-slate-800/65 dark:text-stone-100 dark:shadow-black/25"
      : "text-healing-muted hover:border-healing-mint/25 hover:bg-white/50 hover:text-healing-text hover:shadow-soft dark:text-stone-400 dark:hover:border-healing-sky/15 dark:hover:bg-slate-800/50 dark:hover:text-stone-100",
  ].join(" ");

export default function Sidebar() {
  const { dark, toggle } = useTheme();

  return (
    <aside className="sticky top-0 z-20 flex h-screen w-56 shrink-0 flex-col border-r border-white/35 bg-healing-cream/45 p-5 shadow-soft backdrop-blur-xl transition-all duration-500 dark:border-white/10 dark:bg-slate-900/50 md:w-64">
      <div className="mb-8 flex items-start justify-between gap-2 px-1 pt-1">
        <div>
          <p className="font-medium tracking-wide text-healing-text dark:text-stone-100">心屿</p>
          <p className="mt-1.5 text-xs leading-relaxed text-healing-muted dark:text-stone-500">安静陪伴，不催促</p>
        </div>
        <button
          type="button"
          onClick={toggle}
          className="interaction-btn rounded-xl border border-white/50 bg-white/50 px-2.5 py-1.5 text-[11px] font-medium text-healing-muted shadow-soft hover:bg-white/70 dark:border-white/12 dark:bg-slate-800/55 dark:text-stone-300 dark:hover:bg-slate-800/75"
          aria-pressed={dark}
          title={dark ? "切换为浅色界面" : "切换为深色界面"}
        >
          {dark ? "浅色" : "深色"}
        </button>
      </div>
      <nav className="flex flex-1 flex-col gap-2" aria-label="主导航">
        {items.map(({ to, label, end }) => (
          <NavLink key={to} to={to} end={end} className={linkClass}>
            {label}
          </NavLink>
        ))}
      </nav>
      <p className="mt-auto px-1 pb-2 text-[11px] leading-relaxed text-healing-muted/95 dark:text-stone-500">
        仅供辅助理解，不能代替专业评估。
      </p>
    </aside>
  );
}
