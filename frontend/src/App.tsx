import React, { useEffect, useState } from "react";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { ExecutiveDashboard } from "./pages/ExecutiveDashboard";
import { ClimateAnalyticsDashboard } from "./pages/ClimateAnalyticsDashboard";
import {
  DataQualityPage,
  DataWarehousePage,
  DatasetExplorerPage,
  DistributedDwPage,
} from "./pages/DataEngineeringPages";
import {
  AssociationMiningPage,
  ClassificationAnalysisPage,
  CorrelationAnalysisPage,
  RegressionAnalysisPage,
  StatisticalAnalysisPage,
} from "./pages/DataSciencePages";
import {
  DroughtPredictionPage,
  ExplainableAIPage,
  RegionalVulnerabilityPage,
  ScenarioSimulatorPage,
  YieldPredictionPage,
} from "./pages/PredictivePages";
import { WarehouseOlapDashboard } from "./pages/WarehouseOlapDashboard";
import {
  ModelEvaluationPage,
  UnitLearningPage,
} from "./pages/ResearchLearningPages";
import { api } from "./services/api";
import { GlobalFilters, NavPageId } from "./types";

const DEFAULT_FILTERS: GlobalFilters = {
  district: "All",
  yearStart: 2015,
  yearEnd: 2025,
  season: "All",
  crop: "All",
};

export function App() {
  const [activePage, setActivePage] = useState<NavPageId>("executive");
  const [filters, setFilters] = useState<GlobalFilters>(DEFAULT_FILTERS);
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then((res) => setApiHealthy(res.status === "healthy"))
      .catch(() => setApiHealthy(false));
  }, []);

  const renderPage = () => {
    switch (activePage) {
      case "executive":
        return (
          <ExecutiveDashboard
            filters={filters}
            onChangeFilters={setFilters}
            onResetFilters={() => setFilters(DEFAULT_FILTERS)}
          />
        );
      case "data-explorer":
        return <DatasetExplorerPage />;
      case "data-quality":
        return <DataQualityPage />;
      case "data-warehouse":
        return <DataWarehousePage />;
      case "distributed-dw":
        return <DistributedDwPage />;
      case "olap":
        return <WarehouseOlapDashboard />;
      case "climate-analytics":
        return <ClimateAnalyticsDashboard />;
      case "statistical-analysis":
        return <StatisticalAnalysisPage />;
      case "correlation-analysis":
        return <CorrelationAnalysisPage />;
      case "regression-analysis":
        return <RegressionAnalysisPage />;
      case "association-mining":
        return <AssociationMiningPage />;
      case "classification-analysis":
        return <ClassificationAnalysisPage />;
      case "model-evaluation":
        return <ModelEvaluationPage />;
      case "drought-intelligence":
        return <DroughtPredictionPage />;
      case "crop-yield-prediction":
        return <YieldPredictionPage />;
      case "explainable-ai":
        return <ExplainableAIPage />;
      case "regional-vulnerability":
        return <RegionalVulnerabilityPage />;
      case "scenario-simulation":
        return <ScenarioSimulatorPage />;
      case "academic-findings":
        return <UnitLearningPage />;
      default:
        return null;
    }
  };

  return (
    <DashboardLayout activePage={activePage} onSelectPage={setActivePage} apiHealthy={apiHealthy}>
      <div key={activePage} className="animate-page-enter">
        {renderPage()}
      </div>
    </DashboardLayout>
  );
}

export default App;
