import React, { useState } from "react";
import { AlertTriangle, FlaskConical, Play, Sparkles, Sprout, Sun, Trophy } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartCard,
  DataTable,
  ErrorState,
  LoadingState,
  PageHeader,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const DIST_LIST = ["Solapur", "Pune", "Ahilyanagar", "Nashik", "Satara"];
const CROP_LIST = ["Soybean", "Bajra", "Cotton", "Jowar", "Wheat", "Gram", "Groundnut"];

export const PredictiveLabPage: React.FC = () => {
  const [form, setForm] = useState({
    district: "Solapur",
    month: 7,
    season: "Kharif",
    crop_name: "Bajra",
    rainfall_mm: 85.0,
    temperature_c: 29.5,
    soil_moisture_pct: 52.0,
    humidity_pct: 60.0,
    ndvi_proxy: 0.44,
  });

  const [yieldRes, setYieldRes] = useState<any>(null);
  const [droughtRes, setDroughtRes] = useState<any>(null);
  const [perfTab, setPerfTab] = useState<"regression" | "classification">("regression");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const evalApi = useApi(() => api.getModelsComparison(), []);
  const xaiApi = useApi(() => api.getGlobalXai(), []);

  const runBoth = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setErr(null);
    try {
      const seasonMonths = form.season === "Zaid" ? 2 : 5;
      const [yOut, dOut] = await Promise.all([
        api.predictYield({
          district: form.district,
          season: form.season,
          crop_name: form.crop_name,
          seasonal_rainfall_mm: form.rainfall_mm * seasonMonths,
          mean_temperature_c: form.temperature_c,
          mean_humidity_pct: form.humidity_pct,
          mean_soil_moisture_pct: form.soil_moisture_pct,
          mean_solar_rad_mj: 17.5,
          synthetic_ndvi_proxy: form.ndvi_proxy,
        }),
        api.predictDrought({
          district: form.district,
          month: form.month,
          rainfall_mm: form.rainfall_mm,
          temperature_c: form.temperature_c,
          humidity_pct: form.humidity_pct,
          soil_moisture_pct: form.soil_moisture_pct,
          solar_radiation_mj_m2_day: 17.5,
        }),
      ]);
      setYieldRes(yOut);
      setDroughtRes(dOut);
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setLoading(false);
    }
  };

  if (evalApi.loading || xaiApi.loading) return <LoadingState label="Loading Predictive Lab models & benchmarks..." />;
  if (evalApi.error) return <ErrorState message={evalApi.error} onRetry={evalApi.reload} />;

  const regRows = (evalApi.data?.regression_comparison || []).map((r: any) => ({
    Model: r.model,
    R2_Score: r.test_metrics.r2,
    RMSE: r.test_metrics.rmse,
    MAE: r.test_metrics.mae,
  }));

  const clfRows = (evalApi.data?.classification_comparison || []).map((r: any) => ({
    Model: r.model,
    Accuracy: r.test_metrics.accuracy,
    Macro_F1: r.test_metrics.macro_f1,
    High_Recall: r.test_metrics.high_drought_recall,
  }));

  const featImp = (
    perfTab === "regression"
      ? xaiApi.data?.yield_regressor_permutation_importance
      : xaiApi.data?.drought_classifier_permutation_importance
  )?.slice(0, 6) || [];

  const maxProb = droughtRes
    ? Math.max(...Object.values(droughtRes.class_probabilities as Record<string, number>))
    : 0;

  return (
    <div>
      <PageHeader
        title="Predictive Lab"
        subtitle="Machine Learning Predictions for Crop Yield (Synthetic Demo) and Drought Severity (Real NASA POWER)"
        icon={<FlaskConical className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Panel: Input Parameters */}
        <form onSubmit={runBoth} className="lg:col-span-4 bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-5 space-y-3">
          <div>
            <h3 className="text-sm font-bold text-[#102A38]">Input Parameters</h3>
            <p className="text-xs text-[#5C707D]">Provide current climatic and regional conditions</p>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">District / Region *</label>
              <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                {DIST_LIST.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">Season &amp; Month</label>
              <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value, month: e.target.value === "Kharif" ? 7 : e.target.value === "Rabi" ? 1 : 5 })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                <option value="Kharif">Kharif (Jul)</option>
                <option value="Rabi">Rabi (Jan)</option>
                <option value="Zaid">Zaid (May)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#102A38] mb-1">Crop (Yield Demo)</label>
            <select value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
              {CROP_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">Monthly Rainfall (mm) *</label>
              <input type="number" step="0.5" value={form.rainfall_mm} onChange={(e) => setForm({ ...form, rainfall_mm: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">Temperature (°C) *</label>
              <input type="number" step="0.1" value={form.temperature_c} onChange={(e) => setForm({ ...form, temperature_c: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">Soil Moisture (%) *</label>
              <input type="number" step="0.5" value={form.soil_moisture_pct} onChange={(e) => setForm({ ...form, soil_moisture_pct: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#102A38] mb-1">Humidity (%)</label>
              <input type="number" step="0.5" value={form.humidity_pct} onChange={(e) => setForm({ ...form, humidity_pct: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#102A38] mb-1">NDVI Proxy (0.05 – 0.95)</label>
            <input type="number" step="0.01" min={0.05} max={0.95} value={form.ndvi_proxy} onChange={(e) => setForm({ ...form, ndvi_proxy: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2" />
          </div>

          <div className="pt-1 text-[11px] text-[#5C707D] bg-[#F6F9FB] p-2.5 rounded-xl border border-[#DCE6EC]">
            <div><strong>Yield Model:</strong> {evalApi.data?.metadata?.regression?.selected_model}</div>
            <div><strong>Drought Model:</strong> {evalApi.data?.metadata?.classification?.selected_model}</div>
          </div>

          <button type="submit" disabled={loading} className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm flex items-center justify-center gap-2">
            <Play className="w-3.5 h-3.5" /> {loading ? "Running Models..." : "Run Prediction"}
          </button>
        </form>

        {/* Right Panel: Dual Prediction Results + Feature Importance + Model Performance */}
        <div className="lg:col-span-8 space-y-5">
          {err && <ErrorState message={err} />}

          {/* Prediction Results */}
          <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-4">
            <div className="text-sm font-bold text-[#102A38] mb-3">Prediction Results</div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-2xl border border-[#BEE5DA] bg-gradient-to-br from-[#EAF8F3] to-[#DFF3EC] p-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-11 h-11 rounded-xl bg-[#0F8A74] text-white flex items-center justify-center">
                      <Sprout className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="text-xs font-semibold text-[#526673]">Predicted Crop Yield</div>
                      <div className="text-2xl font-bold text-[#102A38]">
                        {yieldRes ? `${yieldRes.predicted_yield_ton_ha} t/ha` : "— t/ha"}
                      </div>
                    </div>
                  </div>
                  <span className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-white text-[#0F7B5F] border border-[#BEE5DA]">
                    Regression (Demo)
                  </span>
                </div>
                <div className="mt-3 pt-2 border-t border-[#CBEAD9] flex justify-between text-xs text-[#526673]">
                  <span>Test R² (Unseen 2024–25):</span>
                  <strong className="text-[#102A38]">
                    {evalApi.data?.regression_comparison?.find((r: any) => r.model === evalApi.data?.metadata?.regression?.selected_model)?.test_metrics?.r2}
                  </strong>
                </div>
              </div>

              <div className="rounded-2xl border border-[#F8DFB0] bg-gradient-to-br from-[#FFF8EB] to-[#FEF0D4] p-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-11 h-11 rounded-xl bg-[#EA8C2D] text-white flex items-center justify-center">
                      <Sun className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="text-xs font-semibold text-[#526673]">Predicted Drought Severity</div>
                      <div className={`text-2xl font-bold ${droughtRes?.predicted_severity === "High" ? "text-[#9A2621]" : droughtRes?.predicted_severity === "Moderate" ? "text-[#9A6700]" : "text-[#0F7B5F]"}`}>
                        {droughtRes ? droughtRes.predicted_severity : "—"}
                      </div>
                    </div>
                  </div>
                  <span className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-white text-[#C66A08] border border-[#F8DFB0]">
                    Classification
                  </span>
                </div>
                <div className="mt-3 pt-2 border-t border-[#F4DBAC] flex justify-between text-xs text-[#526673]">
                  <span>Predicted Class Probability:</span>
                  <strong className="text-[#102A38]">{droughtRes ? `${(maxProb * 100).toFixed(1)}%` : "Click Run Prediction"}</strong>
                </div>
              </div>
            </div>
          </div>

          {/* Middle 2-Column Row: Feature Importance & Model Performance */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
            <ChartCard
              title="Feature Importance"
              subtitle={`Unseen Test permutation importance (${perfTab === "regression" ? "Yield Regressor" : "Drought Classifier"})`}
            >
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={featImp} layout="vertical" margin={{ top: 5, right: 28, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="feature" width={125} tick={{ fontSize: 10.5 }} />
                    <Tooltip />
                    <Bar dataKey="importance_mean" radius={[0, 6, 6, 0]}>
                      {featImp.map((_: any, i: number) => (
                        <Cell key={i} fill={i < 2 ? "#0F8A74" : i < 4 ? "#42B8A1" : "#EA8C2D"} />
                      ))}
                      <LabelList dataKey="importance_mean" position="right" style={{ fontSize: 10, fontWeight: 600, fill: "#102A38" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title="Model Performance" subtitle="Chronological evaluation on unseen Test (2024–2025)" icon={<Trophy className="w-4 h-4" />}>
              <div className="flex gap-2 mb-3">
                <button
                  onClick={() => setPerfTab("regression")}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold ${perfTab === "regression" ? "bg-[#CFE8FA] text-[#102A38]" : "bg-[#F3F6F9] text-[#5C707D]"}`}
                >
                  Crop Yield – Regression
                </button>
                <button
                  onClick={() => setPerfTab("classification")}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold ${perfTab === "classification" ? "bg-[#CFE8FA] text-[#102A38]" : "bg-[#F3F6F9] text-[#5C707D]"}`}
                >
                  Drought – Classification
                </button>
              </div>
              {perfTab === "regression" ? (
                <DataTable columns={["Model", "R2_Score", "RMSE", "MAE"]} rows={regRows} />
              ) : (
                <DataTable columns={["Model", "Accuracy", "Macro_F1", "High_Recall"]} rows={clfRows} />
              )}
            </ChartCard>
          </div>

          {/* Bottom Key Insights Strip */}
          {yieldRes && droughtRes && (
            <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-4 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div>
                <div className="font-bold text-[#0F7B5F] flex items-center gap-1.5 mb-1"><Sprout className="w-3.5 h-3.5" /> Expected Yield (Demo)</div>
                <p className="text-[#526673]">{yieldRes.explanation_summary}</p>
              </div>
              <div>
                <div className="font-bold text-[#C66A08] flex items-center gap-1.5 mb-1"><AlertTriangle className="w-3.5 h-3.5" /> Drought Risk</div>
                <p className="text-[#526673]">{droughtRes.explanation_summary}</p>
              </div>
              <div>
                <div className="font-bold text-[#1D63B8] flex items-center gap-1.5 mb-1"><Sparkles className="w-3.5 h-3.5" /> Major Influencers</div>
                <p className="text-[#526673]">
                  Top global features: {featImp.slice(0, 3).map((f: any) => f.feature).join(", ")}.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
