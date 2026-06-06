/** 由一组数值计算箱线图五数概括（适用于小样本演示） */
export function boxStats(values) {
  if (!values.length) {
    return { min: 0, q1: 0, median: 0, q3: 0, max: 0 };
  }
  const s = [...values].sort((a, b) => a - b);
  const n = s.length;
  const min = s[0];
  const max = s[n - 1];
  const q = (p) => {
    if (n === 1) return s[0];
    const pos = (n - 1) * p;
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    if (lo === hi) return s[lo];
    return s[lo] + (s[hi] - s[lo]) * (pos - lo);
  };
  return {
    min,
    q1: q(0.25),
    median: q(0.5),
    q3: q(0.75),
    max,
  };
}
