export default function BreathingCircle({ label = "跟着圆环，慢慢呼吸" }) {
  return (
    <div className="flex flex-col items-center py-8">
      <p className="mb-8 max-w-xs text-center text-sm leading-relaxed text-healing-muted dark:text-stone-400">
        {label}
      </p>
      <div className="relative flex h-36 w-36 items-center justify-center md:h-40 md:w-40">
        <span
          className="breath-ring-outer absolute rounded-full border border-healing-mint/40 bg-gradient-to-br from-white/70 to-healing-mint/20 dark:border-healing-sky/20 dark:from-slate-800/60 dark:to-healing-mint/10"
          aria-hidden
        />
        <span
          className="breath-ring-inner absolute rounded-full border border-white/60 bg-healing-cream/50 dark:border-white/10 dark:bg-slate-800/45"
          aria-hidden
        />
        <span className="relative z-10 text-xs font-medium text-healing-muted dark:text-stone-400">呼 · 吸</span>
      </div>
    </div>
  );
}
