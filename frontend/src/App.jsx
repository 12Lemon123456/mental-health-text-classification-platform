import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import CursorGlow from "./components/CursorGlow.jsx";
import FloatingParticles from "./components/FloatingParticles.jsx";
import Home from "./pages/Home.jsx";
import DataAnalysis from "./pages/DataAnalysis.jsx";
import ModelCompare from "./pages/ModelCompare.jsx";
import Stability from "./pages/Stability.jsx";
import ExperimentResults from "./pages/ExperimentResults.jsx";
import ExperimentConfigPage from "./pages/ExperimentConfigPage.jsx";

export default function App() {
  return (
    <div className="healing-bg relative min-h-screen overflow-x-hidden transition-colors duration-700">
      <FloatingParticles />
      <CursorGlow />
      <div
        className="blob -left-20 top-0 h-[420px] w-[420px] bg-gradient-to-br from-healing-mint/35 to-transparent dark:from-healing-mint/12 dark:to-transparent"
        aria-hidden
      />
      <div
        className="blob bottom-10 -right-16 h-[380px] w-[380px] bg-gradient-to-tl from-healing-lilac/30 to-transparent dark:from-healing-lilac/10 dark:to-transparent"
        aria-hidden
      />
      <div
        className="blob left-1/3 top-1/3 h-[300px] w-[300px] bg-gradient-to-br from-healing-sky/25 to-transparent dark:from-healing-sky/10 dark:to-transparent"
        aria-hidden
      />

      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="analysis" element={<DataAnalysis />} />
          <Route path="experiment" element={<ExperimentConfigPage />} />
          <Route path="compare" element={<ModelCompare />} />
          <Route path="stability" element={<Stability />} />
          <Route path="results" element={<ExperimentResults />} />
        </Route>
      </Routes>
    </div>
  );
}
