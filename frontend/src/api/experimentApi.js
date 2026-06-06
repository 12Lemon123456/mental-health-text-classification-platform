/**
 * 实验相关 API：对接 backend_api（FastAPI）
 * 开发环境：vite.config.js 将 /api 代理到 http://127.0.0.1:8000
 * 生产/直连：可设置环境变量 VITE_API_BASE_URL=http://127.0.0.1:8000
 */

/**
 * 解析 Vite 环境变量中的后端根地址（无则走同源相对路径 + 代理）
 * @returns {string}
 */
function getApiBaseUrl() {
  return (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
}

/**
 * 拼接请求 URL：有 base 时拼绝对地址，否则使用 /api/... 走开发代理
 * @param {string} path 须以 / 开头，如 /api/run-experiment
 */
export function apiUrl(path) {
  const base = getApiBaseUrl();
  const p = path.startsWith("/") ? path : `/${path}`;
  return base ? `${base}${p}` : p;
}

/**
 * 将本地表单配置（experimentStorage）转为 POST /api/run-experiment 的请求体
 * @param {Record<string, unknown>} cfg 与 experimentStorage 中保存对象同结构
 * @returns {{
 *   dataset_name: string,
 *   feature_type: string,
 *   model_type: string,
 *   k_fold: number,
 *   seed: number,
 *   stability_enabled: boolean,
 *   cv_shuffle: boolean
 * }}
 */
export function buildRunExperimentPayload(cfg) {
  // 示例数据集：与 psych_text_cls_system/data/sample/test_data.csv 一致
  const dataset_name =
    cfg.dataset === "sample"
      ? "test_data.csv"
      : (cfg.customDatasetPath || "").trim() || "test_data.csv";

  const seedDigits = String(cfg.seed ?? "42").replace(/\D/g, "") || "42";
  const seed = parseInt(seedDigits, 10);

  const k = Number(cfg.cvFolds);
  const k_fold = Number.isFinite(k) ? Math.min(20, Math.max(2, k)) : 5;

  const payload = {
    dataset_name,
    feature_type: cfg.feature,
    model_type: cfg.model,
    k_fold,
    seed,
    // 与界面「多次重复实验」对应：后端 stability_enabled（仅 nb/rf 有效）
    stability_enabled: !!cfg.repeatedExperiments,
    cv_shuffle: cfg.cvShuffle !== false,
  };
  const tc = typeof cfg.textCol === "string" ? cfg.textCol.trim() : "";
  const lc = typeof cfg.labelCol === "string" ? cfg.labelCol.trim() : "";
  if (tc) payload.text_col = tc;
  if (lc) payload.label_col = lc;
  return payload;
}

/**
 * 将 FastAPI 的 detail 统一成可读字符串
 * @param {unknown} detail
 */
function formatErrorDetail(detail) {
  if (detail == null) return "";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((x) => (typeof x === "object" && x.msg ? `${x.loc?.join?.(".")}: ${x.msg}` : JSON.stringify(x)))
      .join("；");
  }
  try {
    return JSON.stringify(detail);
  } catch {
    return String(detail);
  }
}

/**
 * 发起一次实验（同步等待后端跑完 run.py）
 * @param {Record<string, unknown>} cfg 浏览器中保存的实验配置
 * @returns {Promise<object>} RunExperimentResponse
 */
export async function runExperiment(cfg) {
  const body = buildRunExperimentPayload(cfg);
  // 人工排查：确认 seed / k_fold / stability 等是否进入请求体
  console.info(
    "[参数联调] 开始实验 → POST /api/run-experiment 最终请求体 JSON:",
    JSON.stringify(body, null, 2),
  );
  const url = apiUrl("/api/run-experiment");

  let res;
  try {
    res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (e) {
    // 网络层失败：后端未启动、端口错误、断网等
    if (e instanceof TypeError) {
      throw new Error(
        "无法连接实验服务：请确认已在项目根目录启动 backend_api（例如 uvicorn，默认 http://127.0.0.1:8000），" +
          "且本前端 vite.config.js 已将 /api 代理到该地址；若直连后端请设置 VITE_API_BASE_URL。",
      );
    }
    throw e;
  }

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    const detail = formatErrorDetail(data.detail);
    if (res.status === 422) {
      throw new Error(`参数校验失败：${detail || res.statusText}`);
    }
    if (res.status === 400) {
      throw new Error(`请求参数错误：${detail || res.statusText}`);
    }
    if (res.status >= 500) {
      throw new Error(`实验执行失败：${detail || res.statusText}`);
    }
    throw new Error(detail || `${res.status} ${res.statusText}`);
  }

  return data;
}

/**
 * 健康检查：GET /api/health
 * @returns {Promise<boolean>} 服务可用且找到 run.py 时为 true
 */
export async function checkExperimentApiHealth() {
  try {
    const res = await fetch(apiUrl("/api/health"));
    if (!res.ok) return false;
    const j = await res.json();
    return j.status === "ok";
  } catch {
    return false;
  }
}

/**
 * 获取“预生成正式实验”列表
 * @returns {Promise<{ items: Array<{dataset_slug: string, experiment_name: string, result_dir: string}> }>}
 */
export async function listFormalExperiments() {
  const res = await fetch(apiUrl("/api/formal-experiments"));
  if (!res.ok) throw new Error(`获取正式实验列表失败：${res.status} ${res.statusText}`);
  return await res.json();
}

/**
 * 读取一条“预生成正式实验”结果
 * @param {{result_dir: string, experiment_name: string}} params
 */
export async function getFormalExperiment(params) {
  const qs = new URLSearchParams({
    result_dir: params.result_dir,
    experiment_name: params.experiment_name,
  });
  const res = await fetch(apiUrl(`/api/formal-experiment?${qs.toString()}`));
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = formatErrorDetail(data.detail);
    throw new Error(detail || `读取正式实验失败：${res.status} ${res.statusText}`);
  }
  return data;
}

/**
 * 获取“最终正式训练结果（final_runs）”列表
 * @returns {Promise<{ items: Array<{experiment_name: string, model_type?: string, feature_type?: string, dataset_name?: string, mode: string, description?: string, ok: boolean, error?: string}> }>}
 */
export async function listFinalResults() {
  const res = await fetch(apiUrl("/api/final-results"));
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = formatErrorDetail(data.detail);
    throw new Error(detail || `获取正式训练结果列表失败：${res.status} ${res.statusText}`);
  }
  return data;
}

/**
 * 读取一条“最终正式训练结果（final_runs）”
 * @param {string} name 实验名/目录名，例如 final_tfidf_nb_original
 */
export async function getFinalResult(name) {
  const safe = String(name || "").trim();
  const res = await fetch(apiUrl(`/api/final-result/${encodeURIComponent(safe)}`));
  const data = await res.json().catch(() => ({}));
  // 注意：后端约定“结果不完整”也返回 200，但 success=false
  if (!res.ok) {
    const detail = formatErrorDetail(data.detail);
    throw new Error(detail || `读取正式训练结果失败：${res.status} ${res.statusText}`);
  }
  return data;
}

/**
 * 混淆矩阵等结果文件的浏览器 URL（经 Vite 代理或直连后端）
 * @param {string} relativePath 如 results/figures/xxx_confusion_matrix.png
 * @returns {string | null}
 */
export function getResultFileUrl(relativePath) {
  if (!relativePath || typeof relativePath !== "string") return null;
  const qs = new URLSearchParams({ path: relativePath });
  return apiUrl(`/api/result-file?${qs.toString()}`);
}
