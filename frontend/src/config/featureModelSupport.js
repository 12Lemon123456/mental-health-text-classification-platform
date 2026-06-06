/**
 * 特征-模型支持关系（以 psych_text_cls_system/runtime_config_generator.py 的 _TEMPLATE_FILE 为准）
 *
 * 注意：
 * - 这里的 feature_type / model_type 是 /api/run-experiment 的入参枚举
 * - RNN/BiLSTM 在运行时参数里仍使用 feature_type=tfidf（后端模板映射如此定义），
 *   但其配置模板内的 features.type 实际为 char_cnn_rnn（字符序列特征）。
 *
 * 目的：
 * - 前端配置页做联动禁用/自动纠错，避免“可选但后端不支持”
 * - 将“是否适合现场运行/是否建议预生成”用真实训练配置做佐证（epochs/batch_size/模型家族）
 */

export const FEATURE_TYPES = /** @type {const} */ (["tfidf", "bert"]);
export const MODEL_TYPES = /** @type {const} */ (["nb", "rf", "rnn", "bilstm", "bert"]);

/**
 * @typedef {'tfidf'|'bert'} FeatureType
 * @typedef {'nb'|'rf'|'rnn'|'bilstm'|'bert'} ModelType
 * @typedef {{
 *   feature_type: FeatureType,
 *   model_type: ModelType,
 *   supported: boolean,
 *   live_ok: boolean,
 *   suggest_pre_generated: boolean,
 *   note: string
 * }} SupportRow
 */

/** @type {SupportRow[]} */
export const FEATURE_MODEL_SUPPORT = [
  {
    feature_type: "tfidf",
    model_type: "nb",
    supported: true,
    live_ok: true,
    suggest_pre_generated: false,
    note:
      "后端模板映射：('tfidf','nb')->tfidf_nb.yaml；模板 model.family=ml features.type=tfidf，通常耗时可控，适合现场跑通。",
  },
  {
    feature_type: "tfidf",
    model_type: "rf",
    supported: true,
    live_ok: true,
    suggest_pre_generated: false,
    note:
      "后端模板映射：('tfidf','rf')->tfidf_rf.yaml；模板 model.family=ml features.type=tfidf；训练相对可控，适合现场。",
  },
  {
    feature_type: "tfidf",
    model_type: "rnn",
    supported: true,
    live_ok: false,
    suggest_pre_generated: true,
    note:
      "后端模板映射：('tfidf','rnn')->rnn.yaml；模板 model.family=dl features.type=char_cnn_rnn，epochs=12，现场可能等待较久，建议预生成兜底展示。",
  },
  {
    feature_type: "tfidf",
    model_type: "bilstm",
    supported: true,
    live_ok: false,
    suggest_pre_generated: true,
    note:
      "后端模板映射：('tfidf','bilstm')->bilstm.yaml；模板 model.family=dl features.type=char_cnn_rnn，epochs=12，现场可能等待较久，建议预生成兜底展示。",
  },
  {
    feature_type: "bert",
    model_type: "bert",
    supported: true,
    live_ok: false,
    suggest_pre_generated: true,
    note:
      "后端模板映射：('bert','bert')->bert.yaml；模板 model.family=bert features.type=bert，epochs=5 batch_size=8，通常明显慢于 TF-IDF，建议预生成展示。",
  },
  // 显式列出“不支持”行：便于生成表格与前端提示
  {
    feature_type: "bert",
    model_type: "nb",
    supported: false,
    live_ok: false,
    suggest_pre_generated: false,
    note: "后端校验：feature_type=bert 时 model_type 必须为 bert（runtime_config_generator._validate_params）。",
  },
  {
    feature_type: "bert",
    model_type: "rf",
    supported: false,
    live_ok: false,
    suggest_pre_generated: false,
    note: "同上：feature_type=bert 仅支持 model_type=bert。",
  },
  {
    feature_type: "bert",
    model_type: "rnn",
    supported: false,
    live_ok: false,
    suggest_pre_generated: false,
    note: "同上：feature_type=bert 仅支持 model_type=bert。",
  },
  {
    feature_type: "bert",
    model_type: "bilstm",
    supported: false,
    live_ok: false,
    suggest_pre_generated: false,
    note: "同上：feature_type=bert 仅支持 model_type=bert。",
  },
  {
    feature_type: "tfidf",
    model_type: "bert",
    supported: false,
    live_ok: false,
    suggest_pre_generated: false,
    note: "后端校验：model_type=bert 时 feature_type 必须为 bert（runtime_config_generator._validate_params）。",
  },
];

/**
 * @param {string} feature
 * @param {string} model
 */
export function isSupportedCombo(feature, model) {
  return FEATURE_MODEL_SUPPORT.some(
    (r) => r.feature_type === feature && r.model_type === model && r.supported === true,
  );
}

/**
 * 给定 feature，返回允许的 model_type 列表（保持稳定顺序）
 * @param {FeatureType} feature
 * @returns {ModelType[]}
 */
export function allowedModelsForFeature(feature) {
  return FEATURE_MODEL_SUPPORT.filter((r) => r.feature_type === feature && r.supported).map((r) => r.model_type);
}

/**
 * 给定 model，返回唯一合法的 feature_type（若不确定则回退 tfidf）
 * @param {ModelType} model
 * @returns {FeatureType}
 */
export function featureForModelType(model) {
  if (model === "bert") return "bert";
  return "tfidf";
}

/**
 * @param {FeatureType} feature
 * @param {ModelType} model
 * @returns {SupportRow | null}
 */
export function supportRow(feature, model) {
  return FEATURE_MODEL_SUPPORT.find((r) => r.feature_type === feature && r.model_type === model) || null;
}

