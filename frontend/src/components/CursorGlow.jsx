import { useEffect, useState } from "react";
import { useTheme } from "../context/ThemeContext.jsx";

/**
 * 鼠标移动时极低对比柔光，不抢眼
 */
export default function CursorGlow() {
  const { dark } = useTheme();
  const [pos, setPos] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) return;

    let raf = 0;
    const onMove = (e) => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => setPos({ x: e.clientX, y: e.clientY }));
    };
    window.addEventListener("mousemove", onMove, { passive: true });
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("mousemove", onMove);
    };
  }, []);

  const bg = dark
    ? `radial-gradient(480px circle at ${pos.x}px ${pos.y}px, rgba(137, 194, 217, 0.1), transparent 50%)`
    : `radial-gradient(480px circle at ${pos.x}px ${pos.y}px, rgba(168, 218, 220, 0.12), transparent 52%)`;

  return (
    <div
      className="pointer-events-none fixed inset-0 z-[5] transition-[background] duration-500 ease-out"
      style={{ background: bg }}
      aria-hidden
    />
  );
}
