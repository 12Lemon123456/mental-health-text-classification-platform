import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "./Sidebar.jsx";
import PsychCareReminder from "./PsychCareReminder.jsx";
import ExperimentServiceStatusBar from "./ExperimentServiceStatusBar.jsx";
import AmbientBackdrop from "./immersive/AmbientBackdrop.jsx";

export default function Layout() {
  const location = useLocation();

  return (
    <div className="relative flex min-h-screen">
      {/* 轻 3D 沉浸背景：低频、柔和、不抢信息 */}
      <AmbientBackdrop />
      <Sidebar />
      <main className="relative z-10 min-h-screen flex-1 overflow-auto px-5 py-10 pl-4 md:px-12 md:py-14 md:pl-8">
        <div
          key={location.pathname}
          className={`mx-auto animate-page-in ${
            location.pathname === "/results"
              ? "max-w-3xl md:max-w-5xl"
              : "max-w-3xl md:max-w-4xl"
          }`}
        >
          {/* 全站实验服务连接状态（GET /api/health），可复用逻辑见 hooks/useExperimentServiceHealth.js */}
          <ExperimentServiceStatusBar />
          <Outlet />
          <PsychCareReminder />
        </div>
      </main>
    </div>
  );
}
