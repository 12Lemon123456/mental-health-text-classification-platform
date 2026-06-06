/**
 * 柔和线条图标（配色：柔蓝 / 浅青 / 淡紫）
 */
const iconWrap = "h-12 w-12 shrink-0";

export function IconCalm({ className = "" }) {
  return (
    <svg className={`${iconWrap} ${className}`} viewBox="0 0 48 48" fill="none" aria-hidden>
      <circle cx="24" cy="24" r="18" className="stroke-healing-sky/80 dark:stroke-healing-sky/45" strokeWidth="1.5" />
      <path
        d="M16 26c2.5 2 13.5 2 16 0"
        className="stroke-healing-mint/90 dark:stroke-healing-mint/40"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <circle cx="18" cy="20" r="2" className="fill-healing-sky/45 dark:fill-healing-sky/30" />
      <circle cx="30" cy="20" r="2" className="fill-healing-sky/45 dark:fill-healing-sky/30" />
    </svg>
  );
}

export function IconAnxious({ className = "" }) {
  return (
    <svg className={`${iconWrap} ${className}`} viewBox="0 0 48 48" fill="none" aria-hidden>
      <circle cx="24" cy="24" r="18" className="stroke-healing-lilac/75 dark:stroke-healing-lilac/40" strokeWidth="1.5" />
      <path
        d="M14 20h4M30 20h4M18 28h12"
        className="stroke-healing-lilac/70 dark:stroke-healing-lilac/35"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path
        d="M16 32c2-2 14-2 16 0"
        className="stroke-healing-mint/60 dark:stroke-healing-mint/30"
        strokeWidth="1.2"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function IconLow({ className = "" }) {
  return (
    <svg className={`${iconWrap} ${className}`} viewBox="0 0 48 48" fill="none" aria-hidden>
      <path
        d="M24 10c-9 0-16 7-16 16s7 16 16 16 16-7 16-16-7-16-16-16z"
        className="stroke-healing-muted/60 dark:stroke-stone-500/50"
        strokeWidth="1.5"
      />
      <path
        d="M17 24h14"
        className="stroke-healing-muted/55 dark:stroke-stone-500/40"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <circle cx="18" cy="20" r="1.8" className="fill-healing-muted/40 dark:fill-stone-500/35" />
      <circle cx="30" cy="20" r="1.8" className="fill-healing-muted/40 dark:fill-stone-500/35" />
    </svg>
  );
}
