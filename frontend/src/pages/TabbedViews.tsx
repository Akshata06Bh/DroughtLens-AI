import React, { useState } from "react";
import {
  ClassificationAnalysisPage,
  CorrelationAnalysisPage,
  RegressionAnalysisPage,
  StatisticalAnalysisPage,
} from "./DataSciencePages";
import { DataQualityPage, DataWarehousePage, DatasetExplorerPage } from "./DataEngineeringPages";
import { ModelEvaluationPage, UnitLearningPage } from "./ResearchLearningPages";

export const DroughtIntelligencePage: React.FC = () => {
  const [tab, setTab] = useState<"statistics" | "correlation" | "regression" | "classification">("statistics");

  return (
    <div>
      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        {[
          { id: "statistics", label: "Unit 3: Hypothesis Testing" },
          { id: "correlation", label: "Unit 4: Correlation & VIF" },
          { id: "regression", label: "Unit 4: Regression Models" },
          { id: "classification", label: "Unit 6: Classification & Trees" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              tab === t.id
                ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
                : "text-[#526673] hover:bg-[#F3F6F9]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === "statistics" && <StatisticalAnalysisPage />}
      {tab === "correlation" && <CorrelationAnalysisPage />}
      {tab === "regression" && <RegressionAnalysisPage />}
      {tab === "classification" && <ClassificationAnalysisPage />}
    </div>
  );
};

export const DistributedDwPage: React.FC = () => <DataWarehousePage />;

export const DataExplorerCombinedPage: React.FC = () => {
  const [tab, setTab] = useState<"records" | "quality">("records");
  return (
    <div>
      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        <button
          onClick={() => setTab("records")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold ${
            tab === "records" ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm" : "text-[#526673] hover:bg-[#F3F6F9]"
          }`}
        >
          Dataset Records &amp; Dictionary
        </button>
        <button
          onClick={() => setTab("quality")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold ${
            tab === "quality" ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm" : "text-[#526673] hover:bg-[#F3F6F9]"
          }`}
        >
          Data Quality &amp; Outliers Audit
        </button>
      </div>
      {tab === "records" ? <DatasetExplorerPage /> : <DataQualityPage />}
    </div>
  );
};

export const AcademicFindingsCombinedPage: React.FC = () => {
  const [tab, setTab] = useState<"units" | "evaluation">("units");
  return (
    <div>
      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        <button
          onClick={() => setTab("units")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold ${
            tab === "units" ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm" : "text-[#526673] hover:bg-[#F3F6F9]"
          }`}
        >
          Unit-Wise Learning Module (Units 1–6)
        </button>
        <button
          onClick={() => setTab("evaluation")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold ${
            tab === "evaluation" ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm" : "text-[#526673] hover:bg-[#F3F6F9]"
          }`}
        >
          Model Evaluation &amp; Leakage Audit
        </button>
      </div>
      {tab === "units" ? <UnitLearningPage /> : <ModelEvaluationPage />}
    </div>
  );
};
