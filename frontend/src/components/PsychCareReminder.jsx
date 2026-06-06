/**
 * 心理关怀提示卡片：内容区底部，米白/浅绿、温和叙述、非命令式
 */
export default function PsychCareReminder() {
  return (
    <aside
      className="mt-14 rounded-2xl border border-stone-200/60 bg-gradient-to-br from-stone-50 via-emerald-50/50 to-green-50/40 px-5 py-5 shadow-soft backdrop-blur-sm dark:border-stone-700/40 dark:from-stone-900/55 dark:via-emerald-950/30 dark:to-stone-900/45"
      aria-label="心理关怀提示"
    >
      <div className="flex gap-4">
        <div className="shrink-0 self-start pt-0.5 sm:self-center" aria-hidden>
          <svg
            width="48"
            height="56"
            viewBox="0 0 56 64"
            className="h-12 w-10 text-emerald-400/40 sm:h-16 sm:w-14 dark:text-emerald-500/30"
          >
            <ellipse cx="28" cy="58" rx="18" ry="4" fill="currentColor" opacity="0.2" />
            <path
              d="M28 52c-2-12 4-22 12-28-8 6-10 18-8 28"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              opacity="0.5"
            />
            <path
              d="M28 48c-10-8-8-22 2-30 2 10 0 22-2 30"
              fill="rgba(167, 243, 208, 0.28)"
              stroke="currentColor"
              strokeWidth="1.2"
              opacity="0.65"
            />
            <circle cx="22" cy="22" r="3" fill="currentColor" opacity="0.3" />
            <circle cx="34" cy="18" r="2.5" fill="currentColor" opacity="0.22" />
          </svg>
        </div>

        <div className="min-w-0 flex-1 space-y-3">
          <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-stone-500/90 dark:text-stone-500">
            心理关怀
          </p>
          <p className="text-[15px] leading-relaxed text-stone-700/95 dark:text-stone-300/95">
            温柔地对待自己，数据在这里只是辅助理解的一种方式。
          </p>
          <p className="text-[13px] leading-relaxed text-stone-500/95 dark:text-stone-400/90">
            界面上的结果更像是一点参考，而不是对你的全貌。若心里有些沉甸甸，和信任的人慢慢聊聊，或是寻求专业支持，都是可以的路。
          </p>
        </div>
      </div>
    </aside>
  );
}
