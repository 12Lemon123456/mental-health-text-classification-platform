/**
 * 极淡粒子，缓慢漂浮，不干扰阅读
 */
const COUNT = 28;

export default function FloatingParticles() {
  const particles = Array.from({ length: COUNT }, (_, i) => {
    const seed = i * 7919;
    return {
      id: i,
      left: `${(seed % 97) + 1}%`,
      top: `${(seed * 7) % 91}%`,
      size: 2.5 + (i % 5) * 1.2,
      duration: 26 + (i % 12) * 2.5,
      delay: (i % 14) * 1.1,
      opacity: 0.08 + (i % 4) * 0.04,
    };
  });

  return (
    <div className="pointer-events-none fixed inset-0 z-[1] overflow-hidden" aria-hidden>
      {particles.map((p) => (
        <span
          key={p.id}
          className="particle absolute rounded-full bg-healing-mint/50 dark:bg-healing-sky/20"
          style={{
            left: p.left,
            top: p.top,
            width: p.size,
            height: p.size,
            opacity: p.opacity,
            animation: `particle-drift ${p.duration}s ease-in-out ${p.delay}s infinite alternate`,
          }}
        />
      ))}
    </div>
  );
}
