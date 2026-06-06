/**
 * 演示用评估数据（接入后端后可替换为 API 响应）
 * 结构对齐：Mean ± Std、混淆矩阵、易混淆类别对
 */

/** 类别标签（与混淆矩阵行列一致；含临床文本分类常见易混类别） */
export const CLASS_LABELS = ["抑郁", "焦虑", "精分", "抑郁伴焦虑", "双相", "无异常"];

/** 各模型在 K 折 CV 上的指标（macro 口径：precision / recall / f1） */
export const modelPerformance = [
  {
    id: "nb",
    short: "NB",
    name: "朴素贝叶斯",
    accuracy: { mean: 0.682, std: 0.024 },
    precision: { mean: 0.671, std: 0.027 },
    recall: { mean: 0.658, std: 0.029 },
    macroF1: { mean: 0.612, std: 0.031 },
    f1: { mean: 0.612, std: 0.031 },
    weightedF1: { mean: 0.671, std: 0.022 },
  },
  {
    id: "rf",
    short: "RF",
    name: "随机森林",
    accuracy: { mean: 0.721, std: 0.019 },
    precision: { mean: 0.708, std: 0.022 },
    recall: { mean: 0.695, std: 0.024 },
    macroF1: { mean: 0.658, std: 0.027 },
    f1: { mean: 0.658, std: 0.027 },
    weightedF1: { mean: 0.708, std: 0.018 },
  },
  {
    id: "rnn",
    short: "RNN",
    name: "RNN",
    accuracy: { mean: 0.695, std: 0.028 },
    precision: { mean: 0.681, std: 0.031 },
    recall: { mean: 0.672, std: 0.033 },
    macroF1: { mean: 0.631, std: 0.035 },
    f1: { mean: 0.631, std: 0.035 },
    weightedF1: { mean: 0.684, std: 0.025 },
  },
  {
    id: "bilstm",
    short: "BiLSTM",
    name: "BiLSTM",
    accuracy: { mean: 0.748, std: 0.021 },
    precision: { mean: 0.731, std: 0.023 },
    recall: { mean: 0.724, std: 0.025 },
    macroF1: { mean: 0.691, std: 0.024 },
    f1: { mean: 0.691, std: 0.024 },
    weightedF1: { mean: 0.735, std: 0.02 },
  },
  {
    id: "bert",
    short: "BERT",
    name: "BERT 微调",
    accuracy: { mean: 0.793, std: 0.017 },
    precision: { mean: 0.781, std: 0.019 },
    recall: { mean: 0.776, std: 0.02 },
    macroF1: { mean: 0.742, std: 0.021 },
    f1: { mean: 0.742, std: 0.021 },
    weightedF1: { mean: 0.781, std: 0.016 },
  },
];

export const modelShortNames = Object.fromEntries(modelPerformance.map((m) => [m.id, m.short]));

/**
 * 固定多个随机种子下的单次 CV 结果，用于稳定性曲线 / 箱线图
 */
export const stabilityAccuracyBySeed = [
  { seed: 42, nb: 0.671, rf: 0.708, rnn: 0.682, bilstm: 0.731, bert: 0.781 },
  { seed: 52, nb: 0.695, rf: 0.725, rnn: 0.701, bilstm: 0.756, bert: 0.805 },
  { seed: 62, nb: 0.668, rf: 0.718, rnn: 0.689, bilstm: 0.742, bert: 0.788 },
  { seed: 72, nb: 0.701, rf: 0.734, rnn: 0.712, bilstm: 0.761, bert: 0.798 },
  { seed: 82, nb: 0.675, rf: 0.719, rnn: 0.691, bilstm: 0.748, bert: 0.793 },
];

export const stabilityMacroF1BySeed = [
  { seed: 42, nb: 0.598, rf: 0.642, rnn: 0.621, bilstm: 0.678, bert: 0.728 },
  { seed: 52, nb: 0.625, rf: 0.665, rnn: 0.638, bilstm: 0.701, bert: 0.751 },
  { seed: 62, nb: 0.591, rf: 0.651, rnn: 0.615, bilstm: 0.685, bert: 0.735 },
  { seed: 72, nb: 0.632, rf: 0.672, rnn: 0.645, bilstm: 0.698, bert: 0.748 },
  { seed: 82, nb: 0.604, rf: 0.648, rnn: 0.622, bilstm: 0.681, bert: 0.739 },
];

/**
 * 混淆矩阵（行：真实，列：预测；计数）
 * 刻意提高「抑郁↔精分」「抑郁↔抑郁伴焦虑」等混淆以演示易混对
 */
export const confusionMatrixCounts = [
  [38, 4, 9, 11, 2, 1],
  [3, 44, 2, 3, 2, 1],
  [7, 2, 35, 4, 3, 2],
  [10, 3, 5, 34, 2, 1],
  [2, 4, 2, 2, 42, 3],
  [2, 1, 1, 2, 3, 46],
];

export function buildConfusablePairs(matrix, labels, topN = 8) {
  const n = matrix.length;
  const pairs = [];
  for (let i = 0; i < n; i += 1) {
    const rowSum = matrix[i].reduce((a, b) => a + b, 0) || 1;
    for (let j = 0; j < n; j += 1) {
      if (i === j) continue;
      const count = matrix[i][j];
      const rate = count / rowSum;
      pairs.push({
        trueLabel: labels[i],
        predLabel: labels[j],
        pairLabel: `${labels[i]} vs ${labels[j]}`,
        count,
        rate,
        trueIndex: i,
        predIndex: j,
      });
    }
  }
  pairs.sort((a, b) => b.rate - a.rate);
  return pairs.slice(0, topN);
}

export const confusablePairsDemo = buildConfusablePairs(confusionMatrixCounts, CLASS_LABELS, 8);

export function meanStd(values) {
  const n = values.length;
  if (n === 0) return { mean: 0, std: 0 };
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const varSum = values.reduce((s, v) => s + (v - mean) ** 2, 0);
  const std = Math.sqrt(varSum / n);
  return { mean, std };
}

export function formatMeanStd(mean, std, digits = 3) {
  return `${mean.toFixed(digits)} ± ${std.toFixed(digits)}`;
}
