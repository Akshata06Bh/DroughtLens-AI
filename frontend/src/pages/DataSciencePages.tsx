import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, GitBranch, Network, Play, RotateCcw, ScatterChart as ScatterIcon, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  LabelList,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartCard,
  DataTable,
  ErrorState,
  FormulaCard,
  LoadingState,
  MetricCard,
  PageHeader,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const DARK_TOOLTIP = {
  backgroundColor: "#0B2933",
  border: "1px solid #163A4A",
  borderRadius: "12px",
  color: "#FFFFFF",
  fontSize: "12px",
};

const formatP = (p: number) => {
  if (p === 0) return "< 0.0001";
  if (p < 0.0001) return `${p.toExponential(2)} (< 0.0001)`;
  return p.toFixed(4);
};

const StepStrip: React.FC<{ steps: { step: string; title: string; value: string }[] }> = ({ steps }) => (
  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
    {steps.map((s, i) => (
      <div key={i} className="p-3 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC]">
        <div className="text-[10.5px] font-bold uppercase tracking-wider text-[#0F7B5F]">{s.step}: {s.title}</div>
        <div className="text-sm font-bold text-[#102A38] mt-1">{s.value}</div>
      </div>
    ))}
  </div>
);

export const EDAPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getEda(), []);
  if (loading) return <LoadingState label="Loading Exploratory Data Analysis..." />;
  if (error || !data) return <ErrorState message={error || "EDA unavailable"} onRetry={reload} />;

  const uniRows = Object.entries(data.climate_univariate).map(([feature, s]: [string, any]) => ({
    Feature: feature,
    Mean: s.mean,
    Median: s.median,
    Std_Dev: s.std_dev,
    Min: s.min,
    Q1: s.q1,
    Q3: s.q3,
    Max: s.max,
    Skewness: s.skewness,
  }));

  return (
    <div>
      <PageHeader
        title="Exploratory Data Analysis (EDA)"
        subtitle="Univariate, bivariate, and multivariate statistics across NASA POWER monthly climate & seasonal crop yield demo"
        badge="Data-Driven Insights"
      />
      <div className="mb-5">
        <ChartCard title="Univariate Statistical Summary (Monthly Climate, n=660)" subtitle="Central tendency, dispersion, quartiles, and skewness">
          <DataTable columns={["Feature", "Mean", "Median", "Std_Dev", "Min", "Q1", "Q3", "Max", "Skewness"]} rows={uniRows} />
        </ChartCard>
      </div>
    </div>
  );
};

export const StatisticalAnalysisPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getStatSuite(), []);
  const [tab, setTab] = useState<"summary" | "z" | "t" | "chi" | "f" | "workbench">("summary");
  const [testType, setTestType] = useState<"two_sample_t" | "chi_square">("two_sample_t");
  const [metric, setMetric] = useState("Rainfall_mm");
  const [distA, setDistA] = useState("Pune");
  const [distB, setDistB] = useState("Solapur");
  const [liveRes, setLiveRes] = useState<any>(null);

  const runLive = async () => {
    const r = await api.runStatTest({ test_type: testType, metric, district_a: distA, district_b: distB });
    setLiveRes(r);
  };

  if (loading) return <LoadingState label="Running Unit 3 Hypothesis Tests..." />;
  if (error || !data) return <ErrorState message={error || "Stats unavailable"} onRetry={reload} />;

  const zEd = data.z_tests.educational_one_sample_z;
  const zProj = data.z_tests.project_asymptotic_two_sample_z;
  const t1s = data.t_tests.one_sample_solapur_kharif_rain;
  const welch = data.t_tests.welch_two_sample_soil_moisture;
  const paired = data.t_tests.paired_t_kharif_vs_rabi_soil_moisture;
  const chi = data.chi_square_tests.independence_district_vs_severity;
  const chiGof = data.chi_square_tests.goodness_of_fit_high_drought_uniformity;
  const fTest = data.f_and_anova_tests.f_test_rainfall_variance;

  const syllabusSummaryRows = [
    { Test: "Z-Test (Two-Sample: Solapur vs Pune Temp)", Stat_Label: "Z", Statistic: zProj.test_statistic, P_Value: zProj.p_value, Decision: zProj.decision },
    { Test: "T-Test (One-Sample: Solapur Kharif Rain vs 150 mm)", Stat_Label: "t", Statistic: t1s.test_statistic, P_Value: t1s.p_value, Decision: t1s.decision },
    { Test: "T-Test (Welch Two-Sample: Low vs High Soil Moisture)", Stat_Label: "t", Statistic: welch.test_statistic, P_Value: welch.p_value, Decision: welch.decision },
    { Test: "T-Test (Paired: Kharif vs Rabi Soil Moisture)", Stat_Label: "t", Statistic: paired.test_statistic, P_Value: paired.p_value, Decision: paired.decision },
    { Test: "Chi-Square Test (Independence: District × Severity)", Stat_Label: "χ²", Statistic: chi.test_statistic, P_Value: chi.p_value, Decision: chi.decision },
    { Test: "Chi-Square Test (Goodness-of-Fit: High-Drought Uniformity)", Stat_Label: "χ²", Statistic: chiGof.test_statistic, P_Value: chiGof.p_value, Decision: chiGof.decision },
    { Test: "F-Test (Variance Comparison: Pune vs Solapur Rainfall)", Stat_Label: "F", Statistic: fTest.test_statistic, P_Value: fTest.p_value, Decision: fTest.decision },
  ];

  const zCompareChart = [
    { Group: "Solapur Mean (°C)", Temp_C: zProj.means.Solapur_C, Color: "#DC4C41" },
    { Group: "Pune Mean (°C)", Temp_C: zProj.means.Pune_C, Color: "#1E73BE" },
  ];

  const chiChartData = chi.districts.map((d: string, i: number) => ({
    District: d,
    Low: chi.observed_table[i][0],
    Moderate: chi.observed_table[i][1],
    High: chi.observed_table[i][2],
  }));

  const fVarChart = [
    { District: "Pune", Variance_mm2: fTest.variances.Pune_mm2, Color: "#1E73BE" },
    { District: "Solapur", Variance_mm2: fTest.variances.Solapur_mm2, Color: "#DC4C41" },
  ];

  const tGroupChart = [
    { Group: "Low Drought Soil Moisture", Value: welch.means.Low, Color: "#16A37A" },
    { Group: "High Drought Soil Moisture", Value: welch.means.High, Color: "#DC4C41" },
  ];

  return (
    <div>
      <PageHeader
        title="Unit 3 — Statistical Hypothesis Testing"
        subtitle="Complete syllabus implementation with step-by-step outputs: Z-Test, T-Test, Chi-Square Test, and F-Test at α = 0.05"
        icon={<Activity className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <MetricCard label="Z-Test (Solapur vs Pune Temp)" value={`Z = ${zProj.test_statistic}`} explanation={`p = ${formatP(zProj.p_value)} (Reject H₀)`} icon={<Activity className="w-5 h-5" />} tone="blue" />
        <MetricCard label="T-Test (Soil Moisture)" value={`t = ${welch.test_statistic}`} explanation={`p = ${formatP(welch.p_value)} (Cohen's d = ${welch.effect_size_cohens_d})`} icon={<CheckCircle2 className="w-5 h-5" />} tone="mint" />
        <MetricCard label="Chi-Square (District × Severity)" value={`χ² = ${chi.test_statistic}`} explanation={`df = ${chi.df} | p = ${formatP(chi.p_value)}`} icon={<Activity className="w-5 h-5" />} tone="amber" />
        <MetricCard label="F-Test (Rainfall Variance)" value={`F = ${fTest.test_statistic}`} explanation={`df=(${fTest.df1},${fTest.df2}) | p = ${formatP(fTest.p_value)}`} icon={<TrendingUp className="w-5 h-5" />} tone="lavender" />
      </div>

      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        {[
          { id: "summary", label: "All Syllabus Tests Summary" },
          { id: "z", label: "Z-Test" },
          { id: "t", label: "T-Test (One / Two / Paired)" },
          { id: "chi", label: "Chi-Square Test" },
          { id: "f", label: "F-Test (Variance)" },
          { id: "workbench", label: "Live Test Workbench" },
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

      <div key={tab} className="animate-page-enter">
        {tab === "summary" && (
          <ChartCard title="Unit 3 Hypothesis Testing Summary (α = 0.05)" subtitle="Z-Test, T-Test, Chi-Square Test, and F-Test evaluated on NASA POWER Maharashtra climate records">
            <div className="overflow-x-auto border border-[#DCE6EC] rounded-xl">
              <table className="w-full text-left border-collapse text-xs">
                <thead className="bg-[#163A4A] text-white">
                  <tr>
                    <th className="px-3.5 py-2.5">Hypothesis Test</th>
                    <th className="px-3.5 py-2.5">Statistic</th>
                    <th className="px-3.5 py-2.5">p-value</th>
                    <th className="px-3.5 py-2.5">Final Decision (α = 0.05)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6EEF2] bg-white">
                  {syllabusSummaryRows.map((r) => (
                    <tr key={r.Test} className="hover:bg-[#EAF8F3]/60 transition-colors">
                      <td className="px-3.5 py-2.5 font-semibold text-[#102A38]">{r.Test}</td>
                      <td className="px-3.5 py-2.5 font-mono">{r.Stat_Label} = {r.Statistic}</td>
                      <td className="px-3.5 py-2.5">{formatP(r.P_Value)}</td>
                      <td className="px-3.5 py-2.5">
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#EAF8F1] text-[#0F7B5F] border border-[#C4E9D6]">
                          {r.Decision}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </ChartCard>
        )}

        {tab === "z" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Educational Inputs", value: `n=${zEd.inputs.n}, x̄=${zEd.inputs.x_bar}, μ₀=${zEd.inputs.mu_0}, σ=${zEd.inputs.known_sigma}` },
                { step: "Step 2", title: "Standard Error", value: `SE = 18 / √36 = ${zEd.intermediate.standard_error}` },
                { step: "Step 3", title: "Computed Z-Stat", value: `Z = ${zEd.test_statistic} (Crit ±${zEd.intermediate.z_critical_two_tailed})` },
                { step: "Step 4", title: "P-Value & Decision", value: `p = ${formatP(zEd.p_value)} (Reject H₀)` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title={zEd.test_name} subtitle={zEd.research_question}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="One-Sample Z-Test Formula" formula={zEd.formula} note={`H₀: ${zEd.H0}  |  H₁: ${zEd.H1}`} />
                  <div className="p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6] text-[#0F7B5F] font-semibold">
                    Z = {zEd.test_statistic} | p = {formatP(zEd.p_value)} — {zEd.decision}
                  </div>
                  <p className="text-[#5C707D]">{zEd.interpretation}</p>
                </div>
              </ChartCard>

              <ChartCard title={zProj.test_name} subtitle={zProj.research_question}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="Two-Sample Z-Test Formula" formula={zProj.formula} note={`Z = ${zProj.test_statistic} | p = ${formatP(zProj.p_value)}`} />
                  <div className="h-44">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={zCompareChart} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                        <XAxis dataKey="Group" tick={{ fontSize: 11.5 }} />
                        <YAxis domain={[20, 30]} unit="°C" tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                        <Bar dataKey="Temp_C" name="Mean Temperature (°C)" radius={[8, 8, 0, 0]} animationDuration={700}>
                          {zCompareChart.map((c) => <Cell key={c.Group} fill={c.Color} />)}
                          <LabelList dataKey="Temp_C" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="p-2.5 rounded-xl bg-[#EAF8F1] text-[#0F7B5F] font-semibold">{zProj.decision}</div>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {tab === "t" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Sample Means", value: `Low=${welch.means.Low}% vs High=${welch.means.High}%` },
                { step: "Step 2", title: "Welch T-Statistic", value: `t = ${welch.test_statistic}` },
                { step: "Step 3", title: "Effect Size (d)", value: `Cohen's d = ${welch.effect_size_cohens_d}` },
                { step: "Step 4", title: "Decision (α=0.05)", value: `p = ${formatP(welch.p_value)} (Reject H₀)` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="space-y-4">
                <ChartCard title={t1s.test_name} subtitle={t1s.research_question}>
                  <div className="space-y-2 text-xs">
                    <FormulaCard title="One-Sample T-Test" formula={t1s.formula} note={`n = ${t1s.n}, df = ${t1s.df}, Sample Mean = ${t1s.sample_mean} mm, 95% CI = [${t1s.ci_95[0]}, ${t1s.ci_95[1]}]`} />
                    <div className="p-2.5 rounded-xl bg-[#EAF8F1] text-[#0F7B5F] font-semibold">t = {t1s.test_statistic} | p = {formatP(t1s.p_value)} — {t1s.decision}</div>
                  </div>
                </ChartCard>

                <ChartCard title={paired.test_name} subtitle={paired.research_question}>
                  <div className="space-y-2 text-xs">
                    <FormulaCard title="Paired T-Test" formula={paired.formula} note={`Kharif = ${paired.mean_kharif}% vs Rabi = ${paired.mean_rabi}% (n = ${paired.paired_observations} District×Year pairs)`} />
                    <div className="p-2.5 rounded-xl bg-[#EAF8F1] text-[#0F7B5F] font-semibold">t = {paired.test_statistic} | p = {formatP(paired.p_value)} — {paired.decision}</div>
                  </div>
                </ChartCard>
              </div>

              <ChartCard title={welch.test_name} subtitle={welch.research_question}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="Independent Two-Sample T-Test" formula={welch.formula} note={`Cohen's d = ${welch.effect_size_cohens_d} | t = ${welch.test_statistic} | p = ${formatP(welch.p_value)}`} />
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={tGroupChart} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                        <XAxis dataKey="Group" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                        <Bar dataKey="Value" name="Mean Soil Moisture (%)" radius={[8, 8, 0, 0]} animationDuration={700}>
                          {tGroupChart.map((g) => <Cell key={g.Group} fill={g.Color} />)}
                          <LabelList dataKey="Value" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="p-2.5 rounded-xl bg-[#EAF8F1] text-[#0F7B5F] font-semibold">{welch.decision}</div>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {tab === "chi" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Contingency Table", value: "5 Districts × 3 Severity Classes" },
                { step: "Step 2", title: "Degrees of Freedom", value: `df = (5-1)(3-1) = ${chi.df}` },
                { step: "Step 3", title: "Chi-Square Stat", value: `χ² = ${chi.test_statistic} (V=${chi.effect_size_cramers_v})` },
                { step: "Step 4", title: "P-Value & Decision", value: `p = ${formatP(chi.p_value)} (Reject H₀)` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title={chi.test_name} subtitle={chi.research_question}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="Chi-Square Independence" formula={chi.formula} note={`Min Expected Cell = ${chi.min_expected_cell} (≥ 5 satisfied)`} />
                  <DataTable
                    columns={["District", ...chi.severity_levels]}
                    rows={chi.districts.map((d: string, i: number) => ({
                      District: d,
                      Low: `${chi.observed_table[i][0]} (Exp ${chi.expected_table[i][0]})`,
                      Moderate: `${chi.observed_table[i][1]} (Exp ${chi.expected_table[i][1]})`,
                      High: `${chi.observed_table[i][2]} (Exp ${chi.expected_table[i][2]})`,
                    }))}
                  />
                </div>
              </ChartCard>

              <ChartCard title="Observed Drought Severity Counts by District" subtitle="Visual Chi-Square contingency comparison">
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chiChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="District" tick={{ fontSize: 11.5 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Legend wrapperStyle={{ fontSize: 11.5 }} />
                      <Bar dataKey="Low" fill="#1E9E63" radius={[4, 4, 0, 0]} animationDuration={700} />
                      <Bar dataKey="Moderate" fill="#E5A000" radius={[4, 4, 0, 0]} animationDuration={700} />
                      <Bar dataKey="High" fill="#DC4C41" radius={[4, 4, 0, 0]} animationDuration={700} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {tab === "f" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Sample Variances", value: `s₁²=${fTest.variances.Pune_mm2}, s₂²=${fTest.variances.Solapur_mm2}` },
                { step: "Step 2", title: "F-Ratio (s₁²/s₂²)", value: `F = ${fTest.test_statistic}` },
                { step: "Step 3", title: "Degrees of Freedom", value: `df₁ = ${fTest.df1}, df₂ = ${fTest.df2}` },
                { step: "Step 4", title: "P-Value & Decision", value: `p = ${formatP(fTest.p_value)} (Reject H₀)` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title={fTest.test_name} subtitle={fTest.research_question}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="Variance Ratio F-Test Formula" formula={fTest.formula} note={`Levene Robust Stat = ${fTest.levene_robust_stat}`} />
                  <div><strong>H₀:</strong> {fTest.H0} &nbsp;|&nbsp; <strong>H₁:</strong> {fTest.H1}</div>
                  <div className="p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6] text-[#0F7B5F] font-semibold">
                    F = {fTest.test_statistic} | p = {formatP(fTest.p_value)} — {fTest.decision}
                  </div>
                  <p className="text-[#5C707D]">{fTest.assumption_note}</p>
                </div>
              </ChartCard>

              <ChartCard title="Monthly Rainfall Variance Comparison (mm²)" subtitle="Pune monsoon extremes produce 12.67× higher rainfall variance than Solapur">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={fVarChart} margin={{ top: 20, right: 16, left: 10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="District" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Bar dataKey="Variance_mm2" name="Sample Variance (mm²)" radius={[8, 8, 0, 0]} animationDuration={700}>
                        {fVarChart.map((f) => <Cell key={f.District} fill={f.Color} />)}
                        <LabelList dataKey="Variance_mm2" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {tab === "workbench" && (
          <div className="card-surface p-5">
            <div className="text-sm font-bold text-[#102A38] mb-3">Interactive Hypothesis Test Workbench (Live SQLite Warehouse Query)</div>
            <div className="flex flex-wrap items-end gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">Test</label>
                <select value={testType} onChange={(e) => setTestType(e.target.value as any)} className="text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]">
                  <option value="two_sample_t">Two-Sample T-Test</option>
                  <option value="chi_square">Chi-Square Test (District × Severity)</option>
                </select>
              </div>
              {testType !== "chi_square" && (
                <>
                  <div>
                    <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">Metric</label>
                    <select value={metric} onChange={(e) => setMetric(e.target.value)} className="text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]">
                      <option value="Rainfall_mm">Rainfall_mm</option>
                      <option value="Temperature_C">Temperature_C</option>
                      <option value="Humidity_pct">Humidity_pct</option>
                      <option value="Soil_Moisture_pct">Soil_Moisture_pct</option>
                      <option value="Drought_Index">Drought_Index</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">District A</label>
                    <select value={distA} onChange={(e) => setDistA(e.target.value)} className="text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]">
                      {["Pune", "Solapur", "Ahilyanagar", "Nashik", "Satara"].map((d) => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">District B</label>
                    <select value={distB} onChange={(e) => setDistB(e.target.value)} className="text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]">
                      {["Solapur", "Pune", "Ahilyanagar", "Nashik", "Satara"].map((d) => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                </>
              )}
              <button onClick={runLive} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm">
                <Play className="w-3.5 h-3.5" /> Run Live Test
              </button>
            </div>
            {liveRes && (
              <div className="mt-4 p-4 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC] text-xs space-y-1.5 animate-page-enter">
                <div className="font-bold text-[#0F7B5F]">{liveRes.test_type}</div>
                <div>Statistic: <strong>{liveRes.test_statistic}</strong> | p-value: <strong>{formatP(liveRes.p_value)}</strong> | Decision: <strong>{liveRes.decision}</strong></div>
                {liveRes.means && <div>Group Means: {Object.entries(liveRes.means).map(([k, v]) => `${k}: ${v}`).join(" | ")}</div>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export const CorrelationAnalysisPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getCorrelationFull(), []);
  const [matrixMode, setMatrixMode] = useState<"pearson" | "spearman">("pearson");
  const [hoveredCell, setHoveredCell] = useState<{ a: string; b: string; val: number } | null>(null);

  if (loading) return <LoadingState label="Computing Pearson, Spearman & VIF diagnostics..." />;
  if (error || !data) return <ErrorState message={error || "Correlation unavailable"} onRetry={reload} />;

  const feats: string[] = data.features;
  const mat = matrixMode === "pearson" ? data.pearson_matrix : data.spearman_matrix;
  const ed = data.educational_examples;

  const shortName = (s: string) =>
    s.replace("_MJ_m2_day", "").replace("_pct", "%").replace("_mm", "").replace("_C", "°C").replace("Soil_Moisture%", "Soil Moist").replace("Solar_Radiation", "Solar");

  const cellBg = (v: number) => {
    if (v >= 0.7) return "bg-[#16A37A] text-white";
    if (v >= 0.35) return "bg-[#8CD9C0] text-[#102A38]";
    if (v > -0.35) return "bg-[#F3F6F9] text-[#102A38]";
    if (v > -0.7) return "bg-[#F9C6B8] text-[#102A38]";
    return "bg-[#DC4C41] text-white";
  };

  const topPairsChart = (data.comparison_table || []).slice(0, 8).map((r: any) => ({
    pair: `${shortName(r.feature_1)} × ${shortName(r.feature_2)}`,
    Pearson: r.pearson_r,
    Spearman: r.spearman_rho,
  }));

  const vifChart = (data.vif_full_features || []).map((v: any) => ({
    feature: shortName(v.feature),
    actualVif: v.vif,
    flag: v.multicollinearity_flag,
  }));

  return (
    <div>
      <PageHeader
        title="Unit 4 — Correlation Analysis (Pearson & Spearman)"
        subtitle="Interactive Pearson (r) & Spearman Rank (ρ) correlation matrices, feature-pair graphs, and VIF diagnostics (correlation ≠ causation)"
        icon={<ScatterIcon className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-5">
        <div className="xl:col-span-7">
          <ChartCard
            title={`Interactive ${matrixMode === "pearson" ? "Pearson Correlation (r)" : "Spearman Rank Correlation (ρ)"} Matrix`}
            subtitle={hoveredCell ? `Hovered: ${hoveredCell.a} × ${hoveredCell.b} = ${hoveredCell.val}` : "Hover any cell to inspect exact correlation coefficient"}
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex gap-2">
                <button onClick={() => setMatrixMode("pearson")} className={`px-3 py-1.5 rounded-xl text-xs font-semibold ${matrixMode === "pearson" ? "bg-[#0F8A74] text-white" : "bg-[#F3F6F9] text-[#102A38]"}`}>
                  Pearson r
                </button>
                <button onClick={() => setMatrixMode("spearman")} className={`px-3 py-1.5 rounded-xl text-xs font-semibold ${matrixMode === "spearman" ? "bg-[#0F8A74] text-white" : "bg-[#F3F6F9] text-[#102A38]"}`}>
                  Spearman ρ
                </button>
              </div>
              <div className="flex items-center gap-2 text-[10.5px] text-[#5C707D]">
                <span className="inline-block w-3 h-3 rounded bg-[#DC4C41]" /> -1.0
                <span className="inline-block w-3 h-3 rounded bg-[#F3F6F9] border border-[#DCE6EC]" /> 0.0
                <span className="inline-block w-3 h-3 rounded bg-[#16A37A]" /> +1.0
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-[11px] border-separate border-spacing-1">
                <thead>
                  <tr>
                    <th className="p-1" />
                    {feats.map((f) => (
                      <th key={f} className="p-1 font-semibold text-[#5C707D] text-center truncate max-w-[70px]" title={f}>
                        {shortName(f)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {feats.map((rowF) => (
                    <tr key={rowF}>
                      <td className="p-1 font-semibold text-[#102A38] text-right pr-2 whitespace-nowrap">{shortName(rowF)}</td>
                      {feats.map((colF) => {
                        const val = Number(mat[rowF]?.[colF] ?? 0);
                        return (
                          <td
                            key={colF}
                            onMouseEnter={() => setHoveredCell({ a: rowF, b: colF, val })}
                            className={`p-2 text-center font-bold rounded-lg cursor-pointer transition-transform duration-150 hover:scale-105 ${cellBg(val)}`}
                          >
                            {val.toFixed(2)}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </ChartCard>
        </div>

        <div className="xl:col-span-5">
          <ChartCard title="Top Climate Correlations (Pearson vs Spearman)" subtitle="Strongest linear and rank relationships">
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topPairsChart} layout="vertical" margin={{ top: 5, right: 18, left: 10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                  <XAxis type="number" domain={[-1, 1]} tick={{ fontSize: 10.5 }} />
                  <YAxis type="category" dataKey="pair" width={135} tick={{ fontSize: 10 }} />
                  <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="Pearson" fill="#1E73BE" radius={[0, 4, 4, 0]} animationDuration={700} />
                  <Bar dataKey="Spearman" fill="#16A37A" radius={[0, 4, 4, 0]} animationDuration={700} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard title="Multicollinearity Graph (VIF — Full Features)" subtitle="VIF >= 10 indicates severe collinearity">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={vifChart} layout="vertical" margin={{ top: 5, right: 28, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={105} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                <Bar dataKey="actualVif" name="VIF Score" radius={[0, 6, 6, 0]} animationDuration={700}>
                  {vifChart.map((v: any) => (
                    <Cell key={v.feature} fill={v.actualVif >= 10 ? "#DC4C41" : v.actualVif >= 5 ? "#EA8C2D" : "#16A37A"} />
                  ))}
                  <LabelList dataKey="actualVif" position="right" style={{ fontSize: 10, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Manual Pearson & Spearman Verification vs SciPy" subtitle="Exact step-by-step rank and deviation check">
          <DataTable columns={["feature", "vif", "multicollinearity_flag"]} rows={data.vif_reduced_noncollinear} />
          <div className="mt-4 p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6] text-xs space-y-1 text-[#102A38]">
            <div className="font-bold text-[#0F7B5F]">Manual Formula Verification vs SciPy</div>
            <div>Pearson Manual r = <strong>{ed.pearson_manual_demo.r_manual}</strong> == SciPy <strong>{ed.pearson_manual_demo.r_scipy}</strong></div>
            <div>Spearman Manual ρ = <strong>{ed.spearman_manual_demo.rho_manual_untied}</strong> == SciPy <strong>{ed.spearman_manual_demo.rho_scipy}</strong></div>
          </div>
        </ChartCard>
      </div>

      <ChartCard title="Complete Feature-Pair Correlation Comparison Table" subtitle="Pearson r, Spearman ρ, absolute difference, and strength tier">
        <DataTable columns={["feature_1", "feature_2", "pearson_r", "spearman_rho", "diff_abs", "strength"]} rows={data.comparison_table} maxRows={15} />
      </ChartCard>
    </div>
  );
};

export const RegressionAnalysisPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getRegression(), []);
  const [regTab, setRegTab] = useState<"compare" | "slr" | "mlr" | "poly" | "logistic">("compare");

  if (loading) return <LoadingState label="Loading Unit 4 Regression Models..." />;
  if (error || !data) return <ErrorState message={error || "Regression unavailable"} onRetry={reload} />;

  const compRows = data.model_comparison.map((r: any) => ({
    Model: r.model,
    CV_RMSE: r.cv_rmse_mean,
    Val_RMSE: r.val_metrics.rmse,
    Val_R2: r.val_metrics.r2,
    Test_MAE: r.test_metrics.mae,
    Test_RMSE: r.test_metrics.rmse,
    Test_R2: r.test_metrics.r2,
  }));

  const slrChartData = data.manual_slr_demo.x_rainfall_mm.map((x: number, i: number) => ({
    Rainfall_mm: x,
    Actual_Yield: data.manual_slr_demo.y_yield_ton_ha[i],
    Fitted_Line: data.manual_slr_demo.predicted[i],
    Residual: data.manual_slr_demo.residuals[i],
  }));

  const mlrChartData = (data.mlr_coefficients || []).slice(0, 10).map((c: any) => ({
    feature: c.feature,
    coefficient: c.coefficient,
  }));

  const sigmoidData = [-6, -4, -2, -1, 0, 1, 2, 4, 6].map((z) => ({
    z,
    probability: Number((1 / (1 + Math.exp(-z))).toFixed(4)),
  }));

  const logDemo = data.logistic_regression_binary_demo;

  return (
    <div>
      <PageHeader
        title="Unit 4 — Regression Analysis (Simple, Multiple, Polynomial & Logistic)"
        subtitle={`Selected Yield Regressor: ${data.selected_model} (${data.selection_criterion}) | Chronological Test 2024–2025`}
        icon={<TrendingUp className="w-5 h-5" />}
      />

      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        {[
          { id: "compare", label: "All Models & Actual vs Predicted" },
          { id: "slr", label: "Simple Linear Regression" },
          { id: "mlr", label: "Multiple Linear Regression" },
          { id: "poly", label: "Polynomial Regression" },
          { id: "logistic", label: "Logistic Regression" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setRegTab(t.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              regTab === t.id
                ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
                : "text-[#526673] hover:bg-[#F3F6F9]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div key={regTab} className="animate-page-enter">
        {regTab === "compare" && (
          <div className="space-y-5">
            <ChartCard title="Regression Model Comparison (Train 2015–2022 | Val 2023 | Unseen Test 2024–2025)" subtitle="R² measures explained variance, not classification accuracy">
              <DataTable columns={["Model", "CV_RMSE", "Val_RMSE", "Val_R2", "Test_MAE", "Test_RMSE", "Test_R2"]} rows={compRows} />
            </ChartCard>
            <ChartCard title="Unseen Test: Actual vs Predicted Yield" subtitle="Hover points to inspect District, Season & Crop">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis type="number" dataKey="actual_yield" name="Actual Yield" unit=" t/ha" tick={{ fontSize: 11 }} />
                    <YAxis type="number" dataKey="predicted_yield" name="Predicted Yield" unit=" t/ha" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} cursor={{ strokeDasharray: "3 3" }} />
                    <Scatter data={data.test_predictions} fill="#16A37A" animationDuration={700} />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}

        {regTab === "slr" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Sample Means", value: `x̄=${data.manual_slr_demo.x_mean} mm, ȳ=${data.manual_slr_demo.y_mean} t/ha` },
                { step: "Step 2", title: "Slope (b)", value: `b = ${data.manual_slr_demo.manual_slope_b}` },
                { step: "Step 3", title: "Intercept (a)", value: `a = ${data.manual_slr_demo.manual_intercept_a}` },
                { step: "Step 4", title: "Sklearn Match", value: `Verified b == ${data.manual_slr_demo.sklearn_slope}` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title="Simple Linear Regression Table & Formula" subtitle={data.slr_equation}>
                <div className="space-y-3 text-xs">
                  <FormulaCard title="Step-by-Step Equation" formula={data.manual_slr_demo.equation} note="Residual = Actual Yield - Predicted Yield" />
                  <DataTable columns={["Rainfall_mm", "Actual_Yield", "Fitted_Line", "Residual"]} rows={slrChartData} />
                </div>
              </ChartCard>

              <ChartCard title="Fitted Regression Line vs Observed Yield" subtitle="Step-by-step OLS line across rainfall observations">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={slrChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="Rainfall_mm" unit=" mm" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0.5, 2.2]} unit=" t" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="Fitted_Line" name="OLS Fitted Line" stroke="#16A37A" strokeWidth={2.5} dot={false} animationDuration={700} />
                      <Scatter dataKey="Actual_Yield" name="Actual Yield" fill="#1E73BE" />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {regTab === "mlr" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Multiple Linear Regression Coefficients (Graph)" subtitle={`Intercept β₀ = ${data.mlr_intercept} (Positive = increases yield, Negative = lowers yield)`}>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={mlrChartData} layout="vertical" margin={{ top: 5, right: 28, left: 10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="feature" width={135} tick={{ fontSize: 10 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <ReferenceLine x={0} stroke="#102A38" />
                    <Bar dataKey="coefficient" name="β Coefficient" radius={[0, 6, 6, 0]} animationDuration={700}>
                      {mlrChartData.map((c: any) => <Cell key={c.feature} fill={c.coefficient >= 0 ? "#16A37A" : "#DC4C41"} />)}
                      <LabelList dataKey="coefficient" position="right" style={{ fontSize: 10, fontWeight: 700, fill: "#102A38" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
            <ChartCard title="Standardized MLR Coefficients Table" subtitle="Y = β₀ + β₁X₁ + ... + βₙXₙ">
              <DataTable columns={["feature", "coefficient"]} rows={data.mlr_coefficients} maxRows={16} />
            </ChartCard>
          </div>
        )}

        {regTab === "poly" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Polynomial Degree Bias-Variance Comparison" subtitle="Degree 1 (Underfit) vs Degree 2 (Optimal) vs Degree 3 on Validation (2023)">
              <DataTable columns={["degree", "train_rmse", "train_r2", "val_rmse", "val_r2", "fit_diagnosis"]} rows={data.polynomial_degree_comparison} />
            </ChartCard>
            <ChartCard title="Train vs Validation RMSE Across Polynomial Degrees" subtitle="Lower RMSE indicates better generalization">
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.polynomial_degree_comparison}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis dataKey="degree" tickFormatter={(v) => `Deg ${v}`} tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="train_rmse" name="Train RMSE" fill="#1E73BE" radius={[6, 6, 0, 0]} animationDuration={700} />
                    <Bar dataKey="val_rmse" name="Validation RMSE" fill="#16A37A" radius={[6, 6, 0, 0]} animationDuration={700} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}

        {regTab === "logistic" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Logistic Regression (Binary High-Drought Classification)" subtitle={logDemo.task}>
              <div className="space-y-3 text-xs">
                <FormulaCard title="Logistic Sigmoid Equation" formula={logDemo.equation} note={logDemo.disclaimer} />
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                  <div className="p-3 rounded-xl bg-[#EEF6FD] border border-[#CFE2F7]"><strong>Accuracy:</strong> {(logDemo.test_accuracy * 100).toFixed(1)}%</div>
                  <div className="p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6]"><strong>Precision:</strong> {(logDemo.test_precision * 100).toFixed(1)}%</div>
                  <div className="p-3 rounded-xl bg-[#FFF7E8] border border-[#F8DFB0]"><strong>High Recall:</strong> {(logDemo.test_recall * 100).toFixed(1)}%</div>
                  <div className="p-3 rounded-xl bg-[#F3EFFB] border border-[#D7CCF0]"><strong>F1-Score:</strong> {logDemo.test_f1}</div>
                  <div className="p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6]"><strong>ROC-AUC:</strong> {logDemo.test_roc_auc}</div>
                </div>
              </div>
            </ChartCard>
            <ChartCard title="Sigmoid Probability Curve P(Y=1) = 1 / (1 + e⁻ᶻ)" subtitle="Maps linear log-odds z to bounded class probability [0, 1]">
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={sigmoidData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis dataKey="z" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <ReferenceLine y={0.5} stroke="#DC4C41" strokeDasharray="4 2" />
                    <Line type="monotone" dataKey="probability" name="P(High Drought)" stroke="#16A37A" strokeWidth={2.5} dot={{ r: 3 }} animationDuration={700} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}
      </div>
    </div>
  );
};

// Interactive Animated SVG FP-Tree Component
const AnimatedFPTree: React.FC<{ treeRoot: any }> = ({ treeRoot }) => {
  const [visibleDepth, setVisibleDepth] = useState(3);
  const [animKey, setAnimKey] = useState(0);

  const replay = () => {
    setVisibleDepth(0);
    setAnimKey((k) => k + 1);
  };

  useEffect(() => {
    if (visibleDepth >= 3) return;
    const t = setTimeout(() => setVisibleDepth((d) => d + 1), 450);
    return () => clearTimeout(t);
  }, [visibleDepth, animKey]);

  const level1 = Object.values(treeRoot?.children || {}).sort((a: any, b: any) => b.count - a.count).slice(0, 3) as any[];
  const nodes: { id: string; label: string; count: number; x: number; y: number; depth: number; px?: number; py?: number }[] = [
    { id: "root", label: "Root", count: treeRoot?.count || 660, x: 320, y: 36, depth: 0 },
  ];

  const x1Positions = [115, 320, 525];
  level1.forEach((n1, i1) => {
    const x1 = x1Positions[i1] ?? 320;
    nodes.push({ id: `1-${i1}`, label: n1.name, count: n1.count, x: x1, y: 122, depth: 1, px: 320, py: 36 });
    const level2 = Object.values(n1.children || {}).sort((a: any, b: any) => b.count - a.count).slice(0, 2) as any[];
    level2.forEach((n2, i2) => {
      const x2 = x1 + (i2 === 0 ? -46 : 46);
      nodes.push({ id: `2-${i1}-${i2}`, label: n2.name, count: n2.count, x: x2, y: 212, depth: 2, px: x1, py: 122 });
      const level3 = Object.values(n2.children || {}).sort((a: any, b: any) => b.count - a.count).slice(0, 1) as any[];
      level3.forEach((n3, i3) => {
        nodes.push({ id: `3-${i1}-${i2}-${i3}`, label: n3.name, count: n3.count, x: x2, y: 296, depth: 3, px: x2, py: 212 });
      });
    });
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <div className="text-xs text-[#5C707D]">
          Stage: <strong className="text-[#0F7B5F]">Depth {visibleDepth} / 3</strong> (Top frequent branches)
        </div>
        <button
          onClick={replay}
          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-[#EAF8F1] text-[#0F7B5F] border border-[#C4E9D6] text-xs font-semibold hover:bg-[#D4F0E3] transition-colors"
        >
          <RotateCcw className="w-3 h-3" /> Replay Animation
        </button>
      </div>
      <svg viewBox="0 0 640 340" className="w-full h-auto bg-[#F6F9FB] rounded-xl border border-[#DCE6EC]">
        {nodes.map((n) =>
          n.px !== undefined && n.py !== undefined && n.depth <= visibleDepth ? (
            <line
              key={`edge-${n.id}`}
              x1={n.px}
              y1={n.py + 18}
              x2={n.x}
              y2={n.y - 18}
              stroke="#16A37A"
              strokeWidth="2"
              strokeDasharray="4 2"
              opacity={0.75}
            />
          ) : null
        )}
        {nodes.map((n) => {
          const shown = n.depth <= visibleDepth;
          const fill = n.depth === 0 ? "#0B2933" : n.depth === 1 ? "#16A37A" : n.depth === 2 ? "#1E73BE" : "#EA8C2D";
          return (
            <g
              key={n.id}
              style={{
                opacity: shown ? 1 : 0,
                transform: shown ? "scale(1)" : "scale(0.8)",
                transformOrigin: `${n.x}px ${n.y}px`,
                transition: "all 0.45s cubic-bezier(0.16, 1, 0.3, 1)",
              }}
            >
              <rect x={n.x - 54} y={n.y - 19} width="108" height="38" rx="9" fill={fill} />
              <text x={n.x} y={n.y - 2} textAnchor="middle" fill="#FFFFFF" fontSize="9.5" fontWeight="700">
                {n.label.replace("Soil_Moisture_", "Soil_").replace("Temperature_", "Temp_")}
              </text>
              <text x={n.x} y={n.y + 11} textAnchor="middle" fill="#E6F4F0" fontSize="8.5">
                count: {n.count}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};

export const AssociationMiningPage: React.FC = () => {
  const initial = useApi(() => api.getAssociationDefault(), []);
  const [assocTab, setAssocTab] = useState<"core" | "apriori_steps" | "eclat_tid" | "dic" | "sampling" | "partition" | "hash" | "multilevel">("core");
  const [minSup, setMinSup] = useState(0.12);
  const [minConf, setMinConf] = useState(0.55);
  const [minLift, setMinLift] = useState(1.05);
  const [liveData, setLiveData] = useState<any>(null);
  const [mining, setMining] = useState(false);

  const reMine = async () => {
    setMining(true);
    try {
      const res = await api.mineAssociation({ min_support: minSup, min_confidence: minConf, min_lift: minLift });
      setLiveData(res);
    } finally {
      setMining(false);
    }
  };

  if (initial.loading) return <LoadingState label="Mining climate association rules..." />;
  if (initial.error || !initial.data) return <ErrorState message={initial.error || "Association mining unavailable"} onRetry={initial.reload} />;

  const active = liveData || initial.data;
  const rulesRows = (active.rules || []).map((r: any) => ({
    Antecedent: r.antecedent.join(" + "),
    Consequent: r.consequent.join(" + "),
    Count: r.support_count,
    Support: r.support,
    Confidence: r.confidence,
    Lift: r.lift,
  }));

  const ed = initial.data.educational_demos;
  const addTech = ed.additional_techniques;

  const eclatChart = ed.eclat_tidsets.tid_intersections_L2.map((r: any) => ({
    Pair: r.pair.join(" ∩ "),
    Support_Count: r.support_count,
  }));

  const samplingChart = Object.entries(addTech.sampling_technique.sample_frequent_items).map(([Item, Count]) => ({
    Item,
    Count,
  }));

  return (
    <div>
      <PageHeader
        title="Unit 5 — Association Rule Mining"
        subtitle="Apriori, FP-Growth, ECLAT, Dynamic Counting (DIC), Sampling, Partitioning, Hash-Based Technique & Multilevel Mining"
        icon={<Network className="w-5 h-5" />}
      />

      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-1.5">
        {[
          { id: "core", label: "Apriori, FP-Growth & ECLAT" },
          { id: "apriori_steps", label: "Apriori (C₁→L₃)" },
          { id: "eclat_tid", label: "ECLAT TID-Sets" },
          { id: "dic", label: "Dynamic Counting (DIC)" },
          { id: "sampling", label: "Sampling" },
          { id: "partition", label: "Partitioning" },
          { id: "hash", label: "Hash-Based" },
          { id: "multilevel", label: "Multilevel Mining" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setAssocTab(t.id as any)}
            className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all ${
              assocTab === t.id
                ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
                : "text-[#526673] hover:bg-[#F3F6F9]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div key={assocTab} className="animate-page-enter">
        {assocTab === "core" && (
          <>
            <div className="card-surface p-4 mb-5 flex flex-wrap items-end gap-6">
              <div>
                <label className="block text-xs font-semibold text-[#102A38] mb-1">Min Support: {minSup.toFixed(2)}</label>
                <input type="range" min={0.05} max={0.40} step={0.01} value={minSup} onChange={(e) => setMinSup(Number(e.target.value))} className="w-44 accent-[#16A37A]" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#102A38] mb-1">Min Confidence: {minConf.toFixed(2)}</label>
                <input type="range" min={0.30} max={0.95} step={0.05} value={minConf} onChange={(e) => setMinConf(Number(e.target.value))} className="w-44 accent-[#16A37A]" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#102A38] mb-1">Min Lift: {minLift.toFixed(2)}</label>
                <input type="range" min={1.0} max={2.5} step={0.05} value={minLift} onChange={(e) => setMinLift(Number(e.target.value))} className="w-44 accent-[#16A37A]" />
              </div>
              <button onClick={reMine} disabled={mining} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm">
                <Play className="w-3.5 h-3.5" /> {mining ? "Mining..." : "Re-mine Rules"}
              </button>
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-5">
              <div className="xl:col-span-5">
                <ChartCard title="Algorithm Benchmark (Identical Thresholds)" subtitle="Apriori vs FP-Growth vs ECLAT">
                  <DataTable columns={["algorithm", "execution_time_ms", "peak_memory_kb", "frequent_itemset_count", "rule_count"]} rows={active.algorithm_comparison} />
                  <div className="h-44 mt-4">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={active.algorithm_comparison}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                        <XAxis dataKey="algorithm" tick={{ fontSize: 11.5 }} />
                        <YAxis tick={{ fontSize: 11 }} unit=" ms" />
                        <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                        <Bar dataKey="execution_time_ms" name="Runtime (ms)" radius={[6, 6, 0, 0]} animationDuration={700}>
                          <Cell fill="#1E73BE" />
                          <Cell fill="#16A37A" />
                          <Cell fill="#EA8C2D" />
                          <LabelList dataKey="execution_time_ms" position="top" style={{ fontSize: 10.5, fontWeight: 700, fill: "#102A38" }} />
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>
              <div className="xl:col-span-7">
                <ChartCard title="Animated FP-Tree Construction" subtitle="Step-by-step prefix tree compression across frequent climate items">
                  <AnimatedFPTree treeRoot={initial.data.fp_tree?.tree_top_branches} />
                </ChartCard>
              </div>
            </div>

            <ChartCard title={`Discovered Non-Trivial Association Rules (${rulesRows.length})`} subtitle="Dataset-tertile discretization; rules reflect co-occurrence, not causation">
              <DataTable columns={["Antecedent", "Consequent", "Count", "Support", "Confidence", "Lift"]} rows={rulesRows} maxRows={30} />
            </ChartCard>
          </>
        )}

        {assocTab === "apriori_steps" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1 (C₁→L₁)", title: "Frequent 1-Itemsets", value: `${ed.apriori_step_by_step.L1.length} items (≥ 3 tx)` },
                { step: "Step 2 (C₂→L₂)", title: "Frequent 2-Itemsets", value: `${ed.apriori_step_by_step.L2.length} pairs kept` },
                { step: "Step 3 (Join+Prune)", title: "C₃ Candidates", value: `${ed.apriori_step_by_step.C3_after_pruning.length} survived pruning` },
                { step: "Step 4 (L₃)", title: "Final 3-Itemsets", value: `${ed.apriori_step_by_step.L3.length} frequent 3-itemsets` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <ChartCard title="Frequent 1-Itemsets (L₁)" subtitle={`Min Support Count = ${ed.apriori_step_by_step.min_support_count}`}>
                <DataTable columns={["itemset", "count"]} rows={ed.apriori_step_by_step.L1.map((r: any) => ({ itemset: r.itemset.join(", "), count: r.count }))} />
              </ChartCard>
              <ChartCard title="Frequent 2-Itemsets (L₂)" subtitle="Post-pruning pairs">
                <DataTable columns={["itemset", "count"]} rows={ed.apriori_step_by_step.L2.map((r: any) => ({ itemset: r.itemset.join(", "), count: r.count }))} />
              </ChartCard>
              <ChartCard title="Frequent 3-Itemsets (L₃)" subtitle={ed.apriori_step_by_step.apriori_property}>
                <DataTable columns={["itemset", "count"]} rows={ed.apriori_step_by_step.L3.map((r: any) => ({ itemset: r.itemset.join(", "), count: r.count }))} />
              </ChartCard>
            </div>
          </div>
        )}

        {assocTab === "eclat_tid" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Vertical Transform", value: "Map items → TID lists" },
                { step: "Step 2", title: "Frequent L₁ Items", value: `${Object.keys(ed.eclat_tidsets.vertical_tid_sets_L1).length} items ≥ 3 TIDs` },
                { step: "Step 3", title: "TID Intersections", value: `${ed.eclat_tidsets.tid_intersections_L2.length} L₂ pairs found` },
                { step: "Step 4", title: "Strongest Pair", value: `${eclatChart[0]?.Pair} (${eclatChart[0]?.Support_Count})` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
              <ChartCard title="Vertical TID-Sets (L₁)" subtitle="Each item maps directly to its Transaction ID list">
                <DataTable
                  columns={["Item", "TID_Set"]}
                  rows={Object.entries(ed.eclat_tidsets.vertical_tid_sets_L1).map(([item, tids]: [string, any]) => ({ Item: item, TID_Set: tids.join(", ") }))}
                />
              </ChartCard>
              <ChartCard title="TID-Set Intersections (L₂)" subtitle="Frequent 2-itemsets computed via set intersection">
                <DataTable
                  columns={["Pair", "TID_Intersection", "Support_Count"]}
                  rows={ed.eclat_tidsets.tid_intersections_L2.map((r: any) => ({ Pair: r.pair.join(" ∩ "), TID_Intersection: r.tid_set.join(", "), Support_Count: r.support_count }))}
                />
              </ChartCard>
            </div>
            <ChartCard title="ECLAT L₂ Pair Support Counts (Visual Output)" subtitle="Support count derived directly from |TID(A) ∩ TID(B)|">
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={eclatChart} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis dataKey="Pair" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <Bar dataKey="Support_Count" name="TID Support Count" fill="#16A37A" radius={[6, 6, 0, 0]} animationDuration={700}>
                      <LabelList dataKey="Support_Count" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}

        {assocTab === "dic" && (
          <div className="space-y-4">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Interval Size (M)", value: `${addTech.dynamic_itemset_counting_dic.interval_size_demo} transactions / block` },
                { step: "Step 2", title: "Checkpoint 1 (T1–T2)", value: "Promote Rain_Low, Drought_High" },
                { step: "Step 3", title: "Checkpoint 2 (T3–T4)", value: "Add {Rain_Low, Drought_High}" },
                { step: "Step 4", title: "Checkpoint 3 (T5–T6)", value: "Confirm solid frequent sets" },
              ]}
            />
            <ChartCard title="Dynamic Itemset Counting (DIC)" subtitle={addTech.dynamic_itemset_counting_dic.working_principle}>
              <div className="space-y-2 text-xs">
                {addTech.dynamic_itemset_counting_dic.checkpoints.map((cp: string, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6] font-medium text-[#102A38]">{cp}</div>
                ))}
                <div className="pt-2 text-[#5C707D]"><strong>Advantage:</strong> {addTech.dynamic_itemset_counting_dic.advantages} | <strong>Limitation:</strong> {addTech.dynamic_itemset_counting_dic.limitations}</div>
              </div>
            </ChartCard>
          </div>
        )}

        {assocTab === "sampling" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Sampling Technique Output" subtitle={addTech.sampling_technique.working_principle}>
              <div className="space-y-3 text-xs">
                <div><strong>Sample TIDs (4 of 6):</strong> {addTech.sampling_technique.sample_tids.join(", ")}</div>
                <DataTable columns={["Item", "Count"]} rows={samplingChart} />
                <div className="text-[#5C707D]"><strong>Advantage:</strong> {addTech.sampling_technique.advantages}</div>
              </div>
            </ChartCard>
            <ChartCard title="Sample Frequent Item Counts" subtitle="Lowered local support threshold prevents false negatives">
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={samplingChart} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis dataKey="Item" tick={{ fontSize: 10.5 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <Bar dataKey="Count" fill="#1E73BE" radius={[6, 6, 0, 0]} animationDuration={700}>
                      <LabelList dataKey="Count" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}

        {assocTab === "partition" && (
          <ChartCard title="Partitioning Technique (2-Scan Global Candidate Guarantee)" subtitle={addTech.partitioning_technique.working_principle}>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-4 rounded-xl bg-[#EEF6FD] border border-[#CFE2F7]"><strong>Step 1 — Partition 1 (T1–T3) Local Frequent:</strong><div className="mt-1">{addTech.partitioning_technique.partition_1_local_frequent.join(", ")}</div></div>
              <div className="p-4 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6]"><strong>Step 2 — Partition 2 (T4–T6) Local Frequent:</strong><div className="mt-1">{addTech.partitioning_technique.partition_2_local_frequent.join(", ")}</div></div>
              <div className="p-4 rounded-xl bg-[#FFF7E8] border border-[#F8DFB0]"><strong>Step 3 — Global Candidate Union (Scan 2):</strong><div className="mt-1">{addTech.partitioning_technique.global_candidate_union.join(", ")}</div></div>
            </div>
          </ChartCard>
        )}

        {assocTab === "hash" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Hash-Based Technique (DHP-Style Bucket Pruning)" subtitle={`${addTech.hash_based_technique.working_principle} | Hash: ${addTech.hash_based_technique.hash_function}`}>
              <DataTable columns={["bucket", "pair_count", "passes_min_cnt_3"]} rows={addTech.hash_based_technique.buckets} />
            </ChartCard>
            <ChartCard title="Hash Bucket Pair Counts (Cutoff = 3)" subtitle="Green buckets pass to C₂; grey buckets are pruned immediately">
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={addTech.hash_based_technique.buckets} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis dataKey="bucket" tickFormatter={(b) => `Bucket ${b}`} tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                    <ReferenceLine y={3} stroke="#DC4C41" strokeDasharray="4 2" />
                    <Bar dataKey="pair_count" name="Hashed 2-Itemsets" radius={[6, 6, 0, 0]} animationDuration={700}>
                      {addTech.hash_based_technique.buckets.map((b: any) => (
                        <Cell key={b.bucket} fill={b.passes_min_cnt_3 ? "#16A37A" : "#B9CBD5"} />
                      ))}
                      <LabelList dataKey="pair_count" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        )}

        {assocTab === "multilevel" && (
          <ChartCard title="Multilevel Association Rules (Concept Hierarchy)" subtitle={addTech.multilevel_association_rules.working_principle}>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-4 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC]"><strong>Level 0 Concept Hierarchy:</strong><div className="mt-1">Moisture_Deficit → Rain_Low, Soil_Low, Humidity_Low<br />Thermal_Stress → Temp_High</div></div>
              <div className="p-4 rounded-xl bg-[#EAF8F1] border border-[#C4E9D6]"><strong>Level 1 Broad Rule:</strong><div className="mt-1">{addTech.multilevel_association_rules.example_level_1_rule}</div></div>
              <div className="p-4 rounded-xl bg-[#EEF6FD] border border-[#CFE2F7]"><strong>Level 2 Specific Rule:</strong><div className="mt-1">{addTech.multilevel_association_rules.example_level_2_rule}</div></div>
            </div>
          </ChartCard>
        )}
      </div>
    </div>
  );
};

export const ClassificationAnalysisPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getClassification(), []);
  const [clfTab, setClfTab] = useState<"benchmark" | "id3" | "c45" | "cart">("benchmark");

  if (loading) return <LoadingState label="Loading Unit 6 Decision Trees (ID3, C4.5, CART)..." />;
  if (error || !data) return <ErrorState message={error || "Classification unavailable"} onRetry={reload} />;

  const compRows = data.model_comparison.map((r: any) => ({
    Model: r.model,
    Strat_CV_F1: r.stratified_cv_macro_f1,
    Group_CV_F1: r.district_group_cv_macro_f1,
    Val_Macro_F1: r.val_metrics.macro_f1,
    Test_Acc: r.test_metrics.accuracy,
    Test_Macro_F1: r.test_metrics.macro_f1,
    High_Recall: r.test_metrics.high_drought_recall,
  }));

  const selectedEntry = data.model_comparison.find((r: any) => r.model === data.selected_model);
  const cm: number[][] = selectedEntry?.test_metrics?.confusion_matrix || [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  const ed = data.educational_tree_demos;

  return (
    <div>
      <PageHeader
        title="Unit 6 — Classification (ID3, C4.5 & CART Decision Trees)"
        subtitle={`Production Selected: ${data.selected_model} | Leakage-Free (Drought_Index excluded)`}
        badge="Chronological Test 2024–2025"
        icon={<GitBranch className="w-5 h-5" />}
      />

      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-2 mb-5 flex flex-wrap gap-2">
        {[
          { id: "benchmark", label: "Model Benchmark & Confusion Matrix" },
          { id: "id3", label: "ID3 (Entropy & Information Gain)" },
          { id: "c45", label: "C4.5 (Split Info & Gain Ratio)" },
          { id: "cart", label: "CART (Gini & Weighted Gini)" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setClfTab(t.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
              clfTab === t.id
                ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
                : "text-[#526673] hover:bg-[#F3F6F9]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div key={clfTab} className="animate-page-enter">
        {clfTab === "benchmark" && (
          <>
            <div className="mb-5">
              <ChartCard title="Classification Benchmark (Real NASA POWER Monthly Climate)" subtitle={data.selection_justification}>
                <DataTable columns={["Model", "Strat_CV_F1", "Group_CV_F1", "Val_Macro_F1", "Test_Acc", "Test_Macro_F1", "High_Recall"]} rows={compRows} />
              </ChartCard>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title={`Unseen Test Confusion Matrix (${data.selected_model})`} subtitle="Rows = Actual Severity | Columns = Predicted Severity">
                <div className="overflow-x-auto">
                  <table className="w-full text-center border-separate border-spacing-2 text-xs">
                    <thead>
                      <tr>
                        <th className="p-2 text-[#5C707D]">Actual \ Pred</th>
                        {data.class_order.map((c: string) => <th key={c} className="p-2 font-bold text-[#102A38]">{c}</th>)}
                      </tr>
                    </thead>
                    <tbody>
                      {data.class_order.map((rowLbl: string, rIdx: number) => (
                        <tr key={rowLbl}>
                          <td className="p-2 font-bold text-[#102A38]">{rowLbl}</td>
                          {cm[rIdx].map((val: number, cIdx: number) => (
                            <td
                              key={cIdx}
                              className={`p-4 rounded-xl font-bold text-base ${
                                rIdx === cIdx ? "bg-[#16A37A] text-white" : val > 0 ? "bg-[#FEF0D4] text-[#9A6700]" : "bg-[#F3F6F9] text-[#5C707D]"
                              }`}
                            >
                              {val}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </ChartCard>

              <ChartCard title="Test Accuracy vs High-Drought Recall Comparison" subtitle="Prioritizing High-drought detection across all 6 classifiers">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={compRows} margin={{ top: 10, right: 12, left: 0, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="Model" tick={{ fontSize: 9.5 }} interval={0} angle={-12} textAnchor="end" />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="Test_Acc" name="Test Accuracy" fill="#1E73BE" radius={[4, 4, 0, 0]} animationDuration={700} />
                      <Bar dataKey="High_Recall" name="High-Drought Recall" fill="#DC4C41" radius={[4, 4, 0, 0]} animationDuration={700} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </>
        )}

        {clfTab === "id3" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Parent Entropy H(S)", value: `${ed.parent_entropy} bits (8 rows)` },
                { step: "Step 2", title: "Attribute Candidate IG", value: "Rain=0.62, Soil=0.95, Temp=0.62" },
                { step: "Step 3", title: "Best Root Selection", value: `Root = ${ed.id3_best_root} (Max IG)` },
                { step: "Step 4", title: "Tree Outcome", value: "Soil=Dry → High | Soil=Moist → Split" },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title="ID3 Algorithm — Entropy & Information Gain Table" subtitle="H(S) = -Σ pᵢ log₂(pᵢ) | IG = H(S) - Weighted Child Entropy">
                <div className="space-y-3 text-xs">
                  <FormulaCard title="ID3 Formulas" formula="H(S) = -Σ pᵢ log₂(pᵢ)  |  IG = Parent Entropy - Weighted Child Entropy" />
                  <DataTable columns={["attribute", "weighted_child_entropy", "information_gain"]} rows={ed.id3_c45_attribute_selection} />
                </div>
              </ChartCard>

              <ChartCard title="ID3 Information Gain Comparison & Root Tree" subtitle="Soil achieves highest Information Gain (0.9544) and becomes Root">
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={ed.id3_c45_attribute_selection} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="attribute" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 1.1]} tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Bar dataKey="information_gain" name="Information Gain" radius={[8, 8, 0, 0]} animationDuration={700}>
                        {ed.id3_c45_attribute_selection.map((a: any) => (
                          <Cell key={a.attribute} fill={a.attribute === ed.id3_best_root ? "#16A37A" : "#1E73BE"} />
                        ))}
                        <LabelList dataKey="information_gain" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {clfTab === "c45" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Information Gain", value: "Rain=0.62, Soil=0.95, Temp=0.62" },
                { step: "Step 2", title: "Split Information", value: "Rain=1.56, Soil=0.95, Temp=1.56" },
                { step: "Step 3", title: "Gain Ratio = IG / SI", value: "Soil = 1.0000 vs Rain = 0.3988" },
                { step: "Step 4", title: "C4.5 Root Node", value: `Root = ${ed.c45_best_root}` },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title="C4.5 Algorithm — Split Information & Gain Ratio Table" subtitle="Penalizes attributes with many branches">
                <div className="space-y-3 text-xs">
                  <FormulaCard title="C4.5 Formula" formula="Gain Ratio = Information Gain / Split Information" />
                  <DataTable columns={["attribute", "information_gain", "split_information", "gain_ratio"]} rows={ed.id3_c45_attribute_selection} />
                </div>
              </ChartCard>

              <ChartCard title="C4.5 Gain Ratio Comparison" subtitle="Soil achieves Gain Ratio = 1.0000 and is chosen as Root">
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={ed.id3_c45_attribute_selection} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="attribute" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 1.15]} tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Bar dataKey="gain_ratio" name="Gain Ratio" radius={[8, 8, 0, 0]} animationDuration={700}>
                        {ed.id3_c45_attribute_selection.map((a: any) => (
                          <Cell key={a.attribute} fill={a.attribute === ed.c45_best_root ? "#16A37A" : "#EA8C2D"} />
                        ))}
                        <LabelList dataKey="gain_ratio" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}

        {clfTab === "cart" && (
          <div className="space-y-5">
            <StepStrip
              steps={[
                { step: "Step 1", title: "Parent Gini(S)", value: `${ed.parent_gini}` },
                { step: "Step 2", title: "Best Weighted Gini", value: `${ed.cart_binary_splits[0]?.weighted_gini} (${ed.cart_best_split})` },
                { step: "Step 3", title: "Impurity Reduction", value: `${ed.cart_binary_splits[0]?.impurity_reduction}` },
                { step: "Step 4", title: "Sklearn Verification", value: ed.sklearn_cart_verification },
              ]}
            />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard title="CART Algorithm — Binary Gini & Weighted Gini Table" subtitle="Gini = 1 - Σ pᵢ² | Weighted Gini = Σ (nⱼ/n) × Gini(childⱼ)">
                <div className="space-y-3 text-xs">
                  <FormulaCard title="CART Formulas" formula="Gini = 1 - Σ pᵢ²  |  Weighted Gini = Σ (nⱼ/n) × Gini(childⱼ)" />
                  <DataTable columns={["split", "left_count", "right_count", "left_gini", "right_gini", "weighted_gini", "impurity_reduction"]} rows={ed.cart_binary_splits} />
                </div>
              </ChartCard>

              <ChartCard title="CART Impurity Reduction by Candidate Binary Split" subtitle="Higher impurity reduction wins the binary split">
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={ed.cart_binary_splits} margin={{ top: 18, right: 16, left: 0, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                      <XAxis dataKey="split" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 0.5]} tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                      <Bar dataKey="impurity_reduction" name="Impurity Reduction" radius={[8, 8, 0, 0]} animationDuration={700}>
                        {ed.cart_binary_splits.map((s: any) => (
                          <Cell key={s.split} fill={s.split === ed.cart_best_split ? "#16A37A" : "#1E73BE"} />
                        ))}
                        <LabelList dataKey="impurity_reduction" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
