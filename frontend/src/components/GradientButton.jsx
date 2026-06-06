/** 主操作：柔蓝 → 淡紫 → 浅青，低饱和渐变 */
export const gradientLinkClass =
  "interaction-btn inline-flex items-center justify-center rounded-2xl bg-gradient-to-r from-healing-sky/85 via-healing-lilac/75 to-healing-mint/90 px-6 py-3 text-sm font-medium text-healing-text/95 shadow-soft hover:shadow-soft-md active:scale-[0.99] dark:from-slate-700/80 dark:via-slate-800/60 dark:to-healing-mint/25 dark:text-stone-100 dark:shadow-black/25";

export default function GradientButton({ children, onClick, disabled, type = "button", className = "" }) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${gradientLinkClass} disabled:cursor-not-allowed disabled:opacity-45 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-200/40 dark:focus-visible:ring-teal-500/20 ${className}`}
    >
      {children}
    </button>
  );
}
