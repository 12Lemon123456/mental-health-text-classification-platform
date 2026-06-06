/** 实验配置本地持久化（与后端对接时可改为 API） */
export const EXPERIMENT_STORAGE_KEY = "healing-experiment-config-v1";

export const defaultExperimentConfig = {
  dataset: "sample",
  customDatasetPath: "",
  /** 与数据表头一致；留空则使用 text/label 及常见中文列名自动识别 */
  textCol: "",
  labelCol: "",
  feature: "tfidf",
  model: "nb",
  cvFolds: 5,
  cvShuffle: true,
  seed: "42",
  extraSeeds: "",
  repeatedExperiments: false,
};

export function loadExperimentConfig() {
  try {
    const raw = localStorage.getItem(EXPERIMENT_STORAGE_KEY);
    if (!raw) return { ...defaultExperimentConfig };
    return { ...defaultExperimentConfig, ...JSON.parse(raw) };
  } catch {
    return { ...defaultExperimentConfig };
  }
}

export function saveExperimentConfig(cfg) {
  try {
    localStorage.setItem(EXPERIMENT_STORAGE_KEY, JSON.stringify(cfg));
  } catch {
    /* ignore */
  }
}

export function getDefaultExperimentConfig() {
  return { ...defaultExperimentConfig };
}
