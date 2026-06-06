/** 实验配置选项（数据集 / 特征 / 模型），供配置页与摘要展示共用 */

export const DATASET_OPTIONS = [
  { value: "sample", label: "示例数据集（sample.csv）" },
  { value: "custom", label: "自定义数据路径（接入后端后生效）" },
];

export const FEATURE_OPTIONS = [
  {
    value: "tfidf",
    label: "TF-IDF",
    hint: "传统词袋 + 权重，速度快、可解释性好",
    /** 答辩场景：与 NB/RF 同为现场优先路径 */
    defenseHint: "答辩现场·优先推荐",
  },
  {
    value: "bert",
    label: "BERT",
    hint: "上下文语义向量，适合细粒度文本",
    defenseHint: "建议提前跑通并保存结果",
  },
];

export const MODEL_OPTIONS = [
  { value: "nb", label: "朴素贝叶斯（NB）" },
  { value: "rf", label: "随机森林（RF）" },
  { value: "rnn", label: "RNN" },
  { value: "bilstm", label: "BiLSTM" },
  { value: "bert", label: "BERT 微调" },
];
