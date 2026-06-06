import React from "react";
import { motion, useReducedMotion } from "framer-motion";

/**
 * 轻 3D 沉浸式卡片（可复用）
 *
 * 设计目标：
 * - 仍是「疗愈、柔和、专业」：不做夸张旋转/弹跳
 * - hover：轻微抬升 + 阴影增强 + 轻微透视
 * - pointer move：非常轻的视差倾斜（可关闭）
 *
 * 可控项：
 * - enableTilt：是否启用鼠标跟随倾斜（默认 true，但移动端/减弱动效会自动降级）
 * - strength：倾斜强度，建议 4~10（越小越稳）
 */
export default function ImmersiveCard({
  children,
  className = "",
  enableTilt = true,
  strength = 7,
  as: Tag = "div",
  ...rest
}) {
  const reduceMotion = useReducedMotion();
  const ref = React.useRef(null);
  const rafRef = React.useRef(0);

  const [tilt, setTilt] = React.useState({ rx: 0, ry: 0 });

  const safeEnableTilt = enableTilt && !reduceMotion;

  const handleMove = React.useCallback(
    (e) => {
      if (!safeEnableTilt) return;
      // 中文说明：在答辩展示中，保持“轻 3D”，所以只做很小角度、并用 rAF 限流避免抖动
      const el = ref.current;
      if (!el) return;

      const rect = el.getBoundingClientRect();
      const px = (e.clientX - rect.left) / rect.width; // 0~1
      const py = (e.clientY - rect.top) / rect.height; // 0~1

      const ry = (px - 0.5) * strength; // 左右倾斜
      const rx = (0.5 - py) * strength; // 上下倾斜

      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      rafRef.current = requestAnimationFrame(() => setTilt({ rx, ry }));
    },
    [safeEnableTilt, strength],
  );

  const resetTilt = React.useCallback(() => {
    if (!safeEnableTilt) return;
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    setTilt({ rx: 0, ry: 0 });
  }, [safeEnableTilt]);

  React.useEffect(() => {
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  const MotionTag = motion.create(Tag);

  return (
    <MotionTag
      ref={ref}
      onMouseMove={handleMove}
      onMouseLeave={resetTilt}
      onBlur={resetTilt}
      className={`immersive-card ${className}`}
      {...rest}
      style={
        safeEnableTilt
          ? {
              transformStyle: "preserve-3d",
              transform: `perspective(1100px) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg)`,
            }
          : undefined
      }
      // 中文说明：动画尽量“慢、轻、稳”，避免答辩时晃眼或影响可读性
      whileHover={
        reduceMotion
          ? undefined
          : {
              y: -4,
            }
      }
      transition={{ duration: 0.35, ease: "easeOut" }}
    >
      {/* 轻微高光层：增强玻璃拟态的空间感，但不改变主配色 */}
      <div className="immersive-card__sheen" />
      <div className="relative z-[1]">{children}</div>
    </MotionTag>
  );
}

