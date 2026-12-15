import React, { useState } from "react";
import { BookOpen, Download } from "lucide-react";
import {
  ChartCard,
  DataTable,
  ErrorState,
  FormulaCard,
  InsightCard,
  LoadingState,
  PageHeader,
  exportRowsToCsv,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

export const ModelEvaluationPage: React.FC = () => {
  const evalApi = useApi(() => api.getModelsComparison(), []);
  const clfApi = useApi(() => api.getClassification(), []);

  if (evalApi.loading || clfApi.loading) return <LoadingState label="Loading model governance & validation report..." />;
  if (evalApi.error || !evalApi.data) return <ErrorState message={evalApi.error || "Evaluation unavailable"} />;

  const clfRows = evalApi.data.classification_comparison.map((r: any) => ({
    Model: r.model,
    Strat_CV_F1: r.stratified_cv_macro_f1,
    District_Group_CV_F1: r.district_group_cv_macro_f1,
    Val_Macro_F1: r.val_metrics.macro_f1,
    Test_Acc: r.test_metrics.accuracy,
    Test_High_Recall: r.test_metrics.high_drought_recall,
    Overfit_Gap: r.overfitting_gap_acc,
  }));

  const regRows = evalApi.data.regression_comparison.map((r: any) => ({
    Model: r.model,
    CV_RMSE: r.cv_rmse_mean,
    Val_RMSE: r.val_metrics.rmse,
    Test_RMSE: r.test_metrics.rmse,
    Test_MAE: r.test_metrics.mae,
    Test_R2: r.test_metrics.r2,
  }));

  return (
    <div>
      <PageHeader
        title="Model Evaluation & Scientific Validation"
        subtitle="Chronological splits (Train 2015–2022, Val 2023, Unseen Test 2024–2025), GroupKFold & Leakage Audit"
        badge="Zero Target Leakage"
      />

      <div className="mb-5">
        <InsightCard title="Mandatory Leakage Audit" items={evalApi.data.leakage_audit.notes} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard title="Drought Classifier Validation & Test Summary" subtitle={evalApi.data.metadata.classification.selection_justification}>
          <DataTable columns={["Model", "Strat_CV_F1", "District_Group_CV_F1", "Val_Macro_F1", "Test_Acc", "Test_High_Recall", "Overfit_Gap"]} rows={clfRows} />
        </ChartCard>
        <ChartCard title="Yield Regressor Validation & Test Summary (Synthetic Demo)" subtitle={`Selected: ${evalApi.data.metadata.regression.selected_model}`}>
          <DataTable columns={["Model", "CV_RMSE", "Val_RMSE", "Test_RMSE", "Test_MAE", "Test_R2"]} rows={regRows} />
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Model Comparison Overview Chart" subtitle="Generated from unseen Test (2024–2025) evaluations">
          <img src="/static/figures/evaluation_model_comparison.png" alt="Model Comparison" className="w-full rounded-xl border border-[#DCE6EC]" />
        </ChartCard>
        {clfApi.data && (
          <ChartCard title={`Unseen Test Misclassified Samples (${clfApi.data.misclassified_test_count})`} subtitle="Error analysis on 2024–2025 drought classification">
            <DataTable columns={["district", "year", "month", "rainfall_mm", "soil_moisture_pct", "actual", "predicted"]} rows={clfApi.data.misclassified_test_samples} maxRows={12} />
          </ChartCard>
        )}
      </div>
    </div>
  );
};

export const UnitLearningPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getLearningUnits(), []);
  const reports = useApi(() => api.getReports(), []);
  const [selectedUnit, setSelectedUnit] = useState(1);

  if (loading) return <LoadingState label="Loading Six-Unit Interactive Viva Module..." />;
  if (error || !data) return <ErrorState message={error || "Learning module unavailable"} onRetry={reload} />;

  const unit = data.units.find((u: any) => u.unit_number === selectedUnit) || data.units[0];

  return (
    <div>
      <PageHeader
        title="Academic Findings & Six-Unit Learning Module"
        subtitle="Complete syllabus coverage for viva: Definitions, Formulas, Numerical Examples, Python Code & Exportable Reports"
        badge="Units 1 to 6"
        action={
          reports.data?.model_evaluation?.classification_comparison && (
            <button
              onClick={() =>
                exportRowsToCsv(
                  "droughtlens_classification_comparison.csv",
                  reports.data.model_evaluation.classification_comparison.map((r: any) => ({
                    model: r.model,
                    val_macro_f1: r.val_metrics.macro_f1,
                    test_accuracy: r.test_metrics.accuracy,
                    test_macro_f1: r.test_metrics.macro_f1,
                    test_high_recall: r.test_metrics.high_drought_recall,
                  }))
                )
              }
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-semibold shadow-sm"
            >
              <Download className="w-3.5 h-3.5" /> Export Model Report CSV
            </button>
          )
        }
      />

      <div className="flex flex-wrap gap-2 mb-5">
        {data.units.map((u: any) => (
          <button
            key={u.unit_number}
            onClick={() => setSelectedUnit(u.unit_number)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all ${
              selectedUnit === u.unit_number
                ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white border-transparent shadow-sm"
                : "bg-white text-[#102A38] border-[#DCE6EC] hover:bg-[#F3F6F9]"
            }`}
          >
            <BookOpen className="w-3.5 h-3.5" /> Unit {u.unit_number}
          </button>
        ))}
      </div>

      <div key={selectedUnit} className="space-y-5 animate-page-enter">
        {unit.concepts.map((c: any, idx: number) => (
          <div key={idx} className="card-surface p-5 space-y-4">
            <div>
              <h2 className="text-lg font-bold text-[#102A38]">{unit.title}: {c.name}</h2>
              <p className="text-sm text-[#102A38] mt-1">{c.definition}</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-3.5 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC] text-xs">
                <div className="font-bold text-[#0E4A5C] uppercase mb-1">Need &amp; Practical Application</div>
                <p className="text-[#102A38] leading-relaxed">{c.need}</p>
              </div>
              <FormulaCard title="Core Mathematical Formula" formula={c.formula} note={c.working_principle} />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="p-3.5 rounded-xl border border-[#DCE6EC] text-xs">
                <div className="font-bold text-[#102A38] mb-1.5">Step-by-Step Numerical / Warehouse Example</div>
                <pre className="bg-[#F6F9FB] p-2.5 rounded-lg overflow-x-auto text-[11px] max-h-60">
                  {JSON.stringify(c.numerical_example, null, 2)}
                </pre>
              </div>

              <div className="space-y-3 text-xs">
                <div className="p-3.5 rounded-xl border border-[#DCE6EC]">
                  <div className="font-bold text-[#102A38] mb-1">Python Implementation Snippet</div>
                  <pre className="font-mono bg-[#0B2933] text-[#E6F4F0] p-3 rounded-xl overflow-x-auto text-[11px]">
                    {c.python_snippet}
                  </pre>
                </div>
                <div className="p-3.5 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6]">
                  <div className="font-bold text-[#0F7B5F] mb-1">Result Interpretation</div>
                  <p className="text-[#102A38]">{c.interpretation}</p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <InsightCard title="Advantages" items={c.advantages} />
              <InsightCard title="Limitations" items={c.limitations} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
