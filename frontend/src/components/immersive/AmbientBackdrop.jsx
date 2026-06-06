import React from "react";

/**
 * 轻 3D 沉浸式背景层（低干扰）
 * - 只做柔和渐变光斑 + 缓慢漂移
 * - 不改变现有主配色：沿用 healing 令牌（mint/sky/lilac/cream）
 * - 不做高频粒子、闪烁、强对比
 *
 * 说明：该组件应放在 Layout 的最底层（z-0），页面内容在其上（z-10）。
 */
export default function AmbientBackdrop() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
    >
      {/* 基底渐变：保持原有 healing-bg 气质，只增加一点景深层 */}
      <div className="absolute inset-0 healing-bg" />

      {/* 柔光团：低频漂移（CSS 动画在 prefers-reduced-motion 下会被关闭） */}
      <div className="absolute -left-24 top-[-6rem] h-[26rem] w-[26rem] rounded-full bg-healing-sky/25 blur-3xl backdrop-blur-3xl motion-safe:animate-ambient-drift" />
      <div className="absolute -right-28 top-24 h-[30rem] w-[30rem] rounded-full bg-healing-lilac/22 blur-3xl motion-safe:animate-ambient-drift-slow" />
      <div className="absolute bottom-[-10rem] left-1/3 h-[34rem] w-[34rem] -translate-x-1/3 rounded-full bg-healing-mint/18 blur-3xl motion-safe:animate-ambient-drift" />

      {/* 顶层薄雾：用非常轻的白雾统一空间感（不影响可读性） */}
      <div className="absolute inset-0 bg-white/10 dark:bg-black/10" />
    </div>
  );
}

