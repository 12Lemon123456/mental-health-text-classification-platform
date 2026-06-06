/**
 * 「答辩演示友好模式」：仅前端提示策略，不修改后端契约、不拦截请求。
 * - 现场优先：TF-IDF + 朴素贝叶斯 / 随机森林（轻量、时延可控）
 * - 深度/序列：RNN、BiLSTM、BERT 模型，以及 BERT 特征管线 — 耗时可能较长，建议提前准备预生成结果更稳妥
 *
 * 重要：/api/run-experiment 的真实约束以 psych_text_cls_system/runtime_config_generator.py 为准，
 * 其中 feature_type=bert 时 model_type 必须为 bert（前端会据此做联动禁用/自动纠错）。
 */

/** @typedef {'live' | 'preload'} DefenseModelRole */

/** 按模型维度的答辩建议（可随后端扩展模型 id 追加） */
export const MODEL_DEFENSE_ROLE = {
  nb: "live",
  rf: "live",
  rnn: "preload",
  bilstm: "preload",
  bert: "preload",
};

/**
 * 当前特征是否为 BERT（语义向量管线，现场通常慢于 TF-IDF）
 * @param {string} feature
 */
export function isBertFeature(feature) {
  return feature === "bert";
}

/**
 * 是否为答辩现场优先推荐的轻量组合（TF-IDF + NB 或 RF）
 * @param {string} feature
 * @param {string} model
 */
export function isDefenseLivePreferred(feature, model) {
  return feature === "tfidf" && (model === "nb" || model === "rf");
}

/**
 * 是否建议以「预生成结果」为主展示（深度模型或 BERT 特征）
 * 不禁止在线实验，仅作稳定性与时长提示。
 * @param {string} feature
 * @param {string} model
 */
export function shouldSuggestPreGeneratedDemo(feature, model) {
  if (isBertFeature(feature)) return true;
  const role = MODEL_DEFENSE_ROLE[model];
  return role === "preload";
}

/**
 * 主操作区上方的动态摘要（随特征 + 模型变化）
 * @param {string} feature
 * @param {string} model
 * @returns {{ variant: 'live' | 'preload' | 'neutral', title: string, detail: string }}
 */
export function getDefenseDemoSummary(feature, model) {
  if (isBertFeature(feature)) {
    return {
      variant: "preload",
      title: "BERT 特征：仅支持 BERT 模型，现场更建议用预生成结果",
      detail:
        "BERT 向量与下游训练耗时明显高于 TF-IDF；答辩为降低超时风险，可提前跑通并保存图表与指标，现场以录屏或静态页展示。若需现场联调，请预留充足等待时间。",
    };
  }
  if (isDefenseLivePreferred(feature, model)) {
    return {
      variant: "live",
      title: "当前组合适合答辩现场快速演示",
      detail:
        "TF-IDF 配合朴素贝叶斯或随机森林通常在较短时间内可完成交叉验证，流程稳定，适合作为「端到端跑通」的主演示路径。",
    };
  }
  if (shouldSuggestPreGeneratedDemo(feature, model)) {
    return {
      variant: "preload",
      title: "支持该模型在线实验；答辩场景建议展示预生成结果",
      detail:
        "RNN、BiLSTM、BERT 等模型训练与多折验证耗时较长，现场易出现长时间等待。为演示稳定性，建议提前生成混淆矩阵与指标并备用。",
    };
  }
  return {
    variant: "neutral",
    title: "请按机器性能预留等待时间",
    detail: "当前组合未列入默认「快速演示」路径，仍可正常提交；若现场时间有限，可改用 TF-IDF + 朴素贝叶斯 / 随机森林。",
  };
}

/** 页面顶部静态说明（全文案集中于此，便于答辩前微调） */
export const DEFENSE_MODE_INTRO = {
  title: "答辩演示友好说明",
  bullets: [
    "现场优先推荐：TF-IDF + 朴素贝叶斯（NB）或随机森林（RF），轻量、时延可控，适合作为联调主路径。",
    "RNN / BiLSTM / BERT：功能完整保留；为减少冷场与超时，建议提前跑通并保存结果，现场以预生成图表为主、在线运行为辅。",
    "BERT 特征的现场运行仅支持 BERT 模型；其余模型请使用 TF-IDF 特征。",
  ],
};
