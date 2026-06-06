import { useCallback, useEffect, useState } from "react";
import { apiUrl } from "../api/experimentApi.js";

/**
 * 实验服务（FastAPI）连接状态：页面加载时请求 GET /api/health。
 * 任意网络/解析失败均视为未连接，不抛错，避免界面崩溃。
 *
 * @returns {{
 *   connected: boolean | null,
 *   checking: boolean,
 *   recheck: () => Promise<void>
 * }}
 * - connected: null 表示首次检测中；true/false 为已判定结果
 * - checking: 是否正在请求（含手动 recheck）
 */
export function useExperimentServiceHealth() {
  const [connected, setConnected] = useState(null);
  const [checking, setChecking] = useState(true);

  const recheck = useCallback(async () => {
    setChecking(true);
    try {
      const res = await fetch(apiUrl("/api/health"));
      if (!res.ok) {
        setConnected(false);
        return;
      }
      const data = await res.json().catch(() => ({}));
      setConnected(data.status === "ok");
    } catch {
      // 服务未启动、代理未配置、断网等：静默视为未连接
      setConnected(false);
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    recheck();
  }, [recheck]);

  return { connected, checking, recheck };
}
