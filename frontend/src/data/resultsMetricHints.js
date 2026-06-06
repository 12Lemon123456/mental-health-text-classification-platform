/**
 * 指标区悬停说明（答辩友好 · 与 macro 口径一致）
 */
export const METRIC_HINTS = {
  accuracy: {
    title: "Accuracy（准确率）",
    body: "正确预测的样本占全体样本的比例。整体直观，但在类别不均衡时可能被多数类“抬高”，需结合 macro 指标阅读。",
  },
  precision: {
    title: "Precision macro（宏平均精确率）",
    body: "先计算每个类别的精确率，再对各类别取算术平均（macro）。更关注“预测为某类时有多可信”，适合衡量误报风险。",
  },
  recall: {
    title: "Recall macro（宏平均召回率）",
    body: "先计算每个类别的召回率，再对各类别取算术平均。更关注“某类样本被找全的程度”，适合衡量漏报风险。",
  },
  f1: {
    title: "F1 macro（宏平均 F1）",
    body: "各类别 F1 的算术平均，在精确率与召回率之间折中。论文中常用于小样本多类任务的横向对比。",
  },
};
