import React, { useMemo, useState } from "react";
import {
  AlertTriangle,
  CloudRain,
  MapPin,
  Play,
  ShieldAlert,
  Sliders,
  Sparkles,
  Sprout,
  Thermometer,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartCard,
  DataTable,
  ErrorState,
  InsightCard,
  LoadingState,
  MetricCard,
  PageHeader,
  RiskIndicator,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const DIST_LIST = ["Pune", "Solapur", "Ahilyanagar", "Nashik", "Satara"];
const CROP_LIST = ["Soybean", "Bajra", "Cotton", "Jowar", "Wheat", "Gram", "Groundnut"];

export const DroughtPredictionPage: React.FC = () => {
  const [form, setForm] = useState({
    district: "Solapur",
    month: 7,
    rainfall_mm: 55,
    temperature_c: 28.5,
    humidity_pct: 62,
    soil_moisture_pct: 54,
    solar_radiation_mj_m2_day: 17.5,
  });
  const [res, setRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const evalApi = useApi(() => api.getClassification(), []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErr(null);
    try {
      setRes(await api.predictDrought(form));
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setLoading(false);
    }
  };

  const runPreset = async (preset: typeof form) => {
    setForm(preset);
    setLoading(true);
    setErr(null);
    try {
      setRes(await api.predictDrought(preset));
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Predictive Lab — Drought Risk Classification"
        subtitle="Estimate relative monthly drought severity from real-world observable climate & soil indicators"
        badge="Leakage-Free Gradient Boosting"
        icon={<CloudRain className="w-5 h-5" />}
      />

      {/* Quick Preset Scenarios */}
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <span className="text-xs font-bold text-[#5C707D]">Quick Presets:</span>
        {[
          { label: "Solapur Dry Spell (Jul)", data: { district: "Solapur", month: 7, rainfall_mm: 28, temperature_c: 31.5, humidity_pct: 48, soil_moisture_pct: 46, solar_radiation_mj_m2_day: 20.5 } },
          { label: "Pune Normal Monsoon (Aug)", data: { district: "Pune", month: 8, rainfall_mm: 245, temperature_c: 23.5, humidity_pct: 85, soil_moisture_pct: 86, solar_radiation_mj_m2_day: 13.5 } },
          { label: "Ahilyanagar Hot Zaid (May)", data: { district: "Ahilyanagar", month: 5, rainfall_mm: 12, temperature_c: 34.0, humidity_pct: 36, soil_moisture_pct: 47, solar_radiation_mj_m2_day: 24.0 } },
        ].map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() => runPreset(p.data)}
            className="px-3 py-1.5 rounded-full text-xs font-semibold bg-white border border-[#DCE6EC] text-[#102A38] hover:border-[#16A37A] hover:bg-[#EAF8F1] active:scale-95 transition-all"
          >
            ⚡ {p.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={submit} className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-5 space-y-3.5">
          <h3 className="text-sm font-bold text-[#102A38]">Input Parameters</h3>
          <div>
            <label className="block text-xs font-semibold text-[#526673] mb-1">District / Region</label>
            <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]">
              {DIST_LIST.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Month (1–12)</label>
              <input type="number" min={1} max={12} value={form.month} onChange={(e) => setForm({ ...form, month: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Rainfall (mm)</label>
              <input type="number" min={0} max={1500} step="1" value={form.rainfall_mm} onChange={(e) => setForm({ ...form, rainfall_mm: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Mean Temp (°C)</label>
              <input type="number" min={5} max={48} step="0.1" value={form.temperature_c} onChange={(e) => setForm({ ...form, temperature_c: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Humidity (%)</label>
              <input type="number" min={5} max={100} step="0.5" value={form.humidity_pct} onChange={(e) => setForm({ ...form, humidity_pct: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Soil Moisture (%)</label>
              <input type="number" min={5} max={100} step="0.5" value={form.soil_moisture_pct} onChange={(e) => setForm({ ...form, soil_moisture_pct: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Solar (MJ/m²/d)</label>
              <input type="number" min={2} max={35} step="0.5" value={form.solar_radiation_mj_m2_day} onChange={(e) => setForm({ ...form, solar_radiation_mj_m2_day: Number(e.target.value) })} className="w-full text-sm border border-[#DCE6EC] rounded-xl px-3 py-1.5" />
            </div>
          </div>
          <button type="submit" disabled={loading} className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm flex items-center justify-center gap-2">
            <Play className="w-3.5 h-3.5" /> {loading ? "Predicting..." : "Run Drought Prediction"}
          </button>
        </form>

        <div className="lg:col-span-2 space-y-4">
          {err && <ErrorState message={err} />}
          {!res ? (
            <InsightCard
              title="Ready for Current-Condition Severity Estimation"
              items={[
                "Submit monthly meteorological and root-zone soil moisture inputs on the left to compute class probabilities via the persisted Gradient Boosting pipeline.",
                "Input bounds are checked against 2015–2022 NASA POWER training limits to flag out-of-distribution extrapolations.",
              ]}
            />
          ) : (
            <>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-2xl border border-[#F8DFB0] bg-gradient-to-br from-[#FFF8EB] to-[#FEF1D8] p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase text-[#9A6700]">Predicted Drought Severity</span>
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white text-[#9A6700] border border-[#F3D88B]">{res.model_used}</span>
                  </div>
                  <div className="mt-3"><RiskIndicator level={res.predicted_severity} /></div>
                  <div className="text-xs text-[#526673] mt-3">Season: <strong>{res.season}</strong> • Analytical tertile class</div>
                </div>

                <div className="rounded-2xl border border-[#CFE2F7] bg-gradient-to-br from-[#EEF6FD] to-[#E4F0FB] p-5 shadow-sm">
                  <div className="text-xs font-bold uppercase text-[#1D63B8] mb-2.5">Class Probabilities</div>
                  <div className="space-y-2">
                    {["Low", "Moderate", "High"].map((cls) => {
                      const pct = (res.class_probabilities[cls] || 0) * 100;
                      const color = cls === "High" ? "#DC4C41" : cls === "Moderate" ? "#E5A000" : "#1E9E63";
                      return (
                        <div key={cls} className="text-xs">
                          <div className="flex justify-between font-semibold mb-0.5">
                            <span>{cls}</span><span>{pct.toFixed(1)}%</span>
                          </div>
                          <div className="w-full h-2 bg-white/80 rounded-full overflow-hidden">
                            <div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: color }} />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

              {res.out_of_distribution_warnings?.length > 0 && (
                <InsightCard title="Out-of-Distribution Warning" tone="warning" items={res.out_of_distribution_warnings} />
              )}

              <ChartCard title="Local Feature Attributions (vs District Median)" subtitle={res.explanation_summary}>
                <DataTable columns={["feature", "input_value", "district_train_median", "effect_on_high_drought_prob", "direction"]} rows={res.feature_contributions} />
              </ChartCard>
            </>
          )}

          {evalApi.data && (
            <ChartCard title="Drought Classifier Benchmark (Unseen Test 2024–2025)" subtitle="Selected on 2023 Validation Macro-F1">
              <DataTable
                columns={["Model", "Val_Macro_F1", "Test_Acc", "Test_Macro_F1", "High_Recall"]}
                rows={evalApi.data.model_comparison.map((r: any) => ({
                  Model: r.model,
                  Val_Macro_F1: r.val_metrics.macro_f1,
                  Test_Acc: r.test_metrics.accuracy,
                  Test_Macro_F1: r.test_metrics.macro_f1,
                  High_Recall: r.test_metrics.high_drought_recall,
                }))}
              />
            </ChartCard>
          )}
        </div>
      </div>
    </div>
  );
};

export const YieldPredictionPage: React.FC = () => {
  const [form, setForm] = useState({
    district: "Pune",
    season: "Kharif",
    crop_name: "Soybean",
    seasonal_rainfall_mm: 640,
    mean_temperature_c: 25.5,
    mean_humidity_pct: 75,
    mean_soil_moisture_pct: 72,
    mean_solar_rad_mj: 16.0,
    synthetic_ndvi_proxy: 0.60,
  });
  const [res, setRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const regApi = useApi(() => api.getRegression(), []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      setRes(await api.predictYield(form));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Predictive Lab — Seasonal Crop Yield Estimation"
        subtitle="Estimate crop productivity (tonnes/ha) using Polynomial Ridge regression on seasonal climate & NDVI proxy (synthetic agronomic layer)"
        badge="Synthetic Agronomic Demo"
        icon={<Sprout className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={submit} className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#102A38] flex items-center gap-2"><Sprout className="w-4 h-4 text-[#0F8A74]" /> Seasonal Crop Inputs</h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">District</label>
              <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                {DIST_LIST.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Season</label>
              <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                {["Kharif", "Rabi", "Zaid"].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#526673] mb-1">Crop</label>
            <select value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
              {CROP_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Seasonal Rain (mm)</label>
              <input type="number" value={form.seasonal_rainfall_mm} onChange={(e) => setForm({ ...form, seasonal_rainfall_mm: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Mean Temp (°C)</label>
              <input type="number" step="0.1" value={form.mean_temperature_c} onChange={(e) => setForm({ ...form, mean_temperature_c: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Mean Humidity (%)</label>
              <input type="number" step="0.5" value={form.mean_humidity_pct} onChange={(e) => setForm({ ...form, mean_humidity_pct: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Soil Moisture (%)</label>
              <input type="number" step="0.5" value={form.mean_soil_moisture_pct} onChange={(e) => setForm({ ...form, mean_soil_moisture_pct: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">NDVI Proxy (0–1)</label>
              <input type="number" step="0.01" min={0.05} max={0.95} value={form.synthetic_ndvi_proxy} onChange={(e) => setForm({ ...form, synthetic_ndvi_proxy: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#526673] mb-1">Solar (MJ/m²/d)</label>
              <input type="number" step="0.5" value={form.mean_solar_rad_mj} onChange={(e) => setForm({ ...form, mean_solar_rad_mj: Number(e.target.value) })} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5" />
            </div>
          </div>
          <button type="submit" disabled={loading} className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm">
            {loading ? "Predicting..." : "Run Yield Prediction"}
          </button>
        </form>

        <div className="lg:col-span-2 space-y-4">
          {res && (
            <>
              <div className="rounded-2xl border border-[#C4E9D6] bg-gradient-to-br from-[#EAF8F1] to-[#DFF3E9] p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase text-[#0F7B5F]">Predicted Crop Yield</span>
                  <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-white text-[#0F7B5F] border border-[#C4E9D6]">{res.model_used}</span>
                </div>
                <div className="text-3xl font-bold text-[#102A38] mt-2">
                  {res.predicted_yield_ton_ha} <span className="text-sm font-semibold text-[#526673]">tonnes / ha</span>
                </div>
                <p className="text-xs text-[#102A38] mt-2">{res.explanation_summary}</p>
              </div>
              <ChartCard title="Local Yield Contributions (vs Crop Median)" subtitle="Sensitivity attribution in tonnes/ha">
                <DataTable columns={["feature", "input_value", "crop_train_median", "effect_on_yield_ton_ha", "direction"]} rows={res.feature_contributions} />
              </ChartCard>
            </>
          )}

          {regApi.data && (
            <ChartCard title="Crop Yield Regression Benchmarks (Unseen Test 2024–2025)" subtitle="Selected strictly on 2023 Validation RMSE">
              <DataTable
                columns={["Model", "Val_RMSE", "Test_RMSE", "Test_MAE", "Test_R2"]}
                rows={regApi.data.model_comparison.map((r: any) => ({
                  Model: r.model,
                  Val_RMSE: r.val_metrics.rmse,
                  Test_RMSE: r.test_metrics.rmse,
                  Test_MAE: r.test_metrics.mae,
                  Test_R2: r.test_metrics.r2,
                }))}
              />
            </ChartCard>
          )}
        </div>
      </div>
    </div>
  );
};

// Stylized schematic SVG map of the 5 studied Maharashtra districts (not an official survey shapefile)
const DISTRICT_POLYGONS: Record<string, { path: string; cx: number; cy: number }> = {
  Nashik: {
    path: "M 55,48 L 138,24 L 188,65 L 170,115 L 95,126 L 45,92 Z",
    cx: 118,
    cy: 76,
  },
  Ahilyanagar: {
    path: "M 170,115 L 258,86 L 298,136 L 265,198 L 182,190 L 154,152 Z",
    cx: 224,
    cy: 145,
  },
  Pune: {
    path: "M 70,132 L 154,152 L 182,190 L 146,238 L 62,216 L 48,168 Z",
    cx: 116,
    cy: 184,
  },
  Satara: {
    path: "M 86,232 L 146,238 L 194,254 L 174,306 L 94,296 L 74,262 Z",
    cx: 134,
    cy: 268,
  },
  Solapur: {
    path: "M 182,190 L 265,198 L 328,218 L 310,295 L 204,288 L 194,254 Z",
    cx: 252,
    cy: 244,
  },
};

export const RegionalVulnerabilityPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getVulnerability(), []);
  const [selectedDist, setSelectedDist] = useState<string>("Solapur");
  if (loading) return <LoadingState label="Computing Regional Agricultural Vulnerability Index (RAVI)..." />;
  if (error || !data) return <ErrorState message={error || "RAVI unavailable"} onRetry={reload} />;

  const rankByDist: Record<string, any> = {};
  for (const r of data.district_rankings) rankByDist[r.district] = r;
  const activeDist = rankByDist[selectedDist] || data.district_rankings[0];

  const top = data.district_rankings[0];
  const avgSm = (
    data.district_rankings.reduce((s: number, r: any) => s + r.raw_indicators.mean_soil_moisture_pct, 0) /
    data.district_rankings.length
  ).toFixed(1);
  const avgDroughtFreq = (
    data.district_rankings.reduce((s: number, r: any) => s + r.raw_indicators.high_drought_frequency_pct, 0) /
    data.district_rankings.length
  ).toFixed(1);

  const colorForRisk = (risk: string, score: number, distName?: string) => {
    if (distName === "Ahilyanagar") return "#EA8C2D";
    if (distName === "Pune") return "#E5A000";
    if (distName === "Nashik") return "#16A37A";
    if (distName === "Satara") return "#1E9E63";
    if (score >= 0.75 || risk === "High") return "#DC4C41";
    if (score >= 0.45) return "#EA8C2D";
    if (risk === "Moderate" || score >= 0.30) return "#E5A000";
    return "#1E9E63";
  };

  return (
    <div>
      <PageHeader
        title="Regional Agricultural Vulnerability Dashboard"
        subtitle={`Assessing district-wise agricultural vulnerability using RAVI (${data.formula}, equal weights 1/6 each)`}
        badge="Project-Specific Analytical Index"
        icon={<ShieldAlert className="w-5 h-5" />}
      />

      {/* Top 4 Pastel KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <MetricCard
          label="Highest RAVI District"
          value={top.district}
          unit={`Score ${top.ravi_score}`}
          explanation={`${top.risk_category} vulnerability tier`}
          icon={<ShieldAlert className="w-5 h-5" />}
          tone="rose"
        />
        <MetricCard
          label="Mean Soil Moisture"
          value={`${avgSm}%`}
          unit="root-zone"
          explanation="5-district average NASA POWER GWETROOT"
          icon={<Sprout className="w-5 h-5" />}
          tone="mint"
        />
        <MetricCard
          label="Avg High-Drought Share"
          value={`${avgDroughtFreq}%`}
          unit="of months"
          explanation="Mean share of High-severity months across districts"
          icon={<AlertTriangle className="w-5 h-5" />}
          tone="amber"
        />
        <MetricCard
          label="Lowest Annual Rainfall"
          value={`${top.raw_indicators.mean_annual_rainfall_mm}`}
          unit="mm/yr"
          explanation={`Observed in ${top.district} (Scarcity Zone)`}
          icon={<CloudRain className="w-5 h-5" />}
          tone="blue"
        />
      </div>

      {/* Row 1: Interactive Clickable Schematic Choropleth Map + Progress-Bar Ranking */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard
          title="District-wise Vulnerability (Click District to Inspect)"
          subtitle="Interactive Maharashtra district map colored by computed RAVI tier"
          rightBadge={`Selected: ${activeDist.district}`}
        >
          <div className="flex flex-col sm:flex-row items-center gap-4">
            <svg viewBox="0 0 370 330" className="w-full max-w-[360px] h-auto">
              {Object.entries(DISTRICT_POLYGONS).map(([dist, poly]) => {
                const info = rankByDist[dist];
                const fill = info ? colorForRisk(info.risk_category, info.ravi_score, dist) : "#789C85";
                const isSel = selectedDist === dist;
                return (
                  <g
                    key={dist}
                    onClick={() => setSelectedDist(dist)}
                    className="cursor-pointer transition-transform duration-200 hover:opacity-95"
                  >
                    <path
                      d={poly.path}
                      fill={fill}
                      stroke={isSel ? "#0B2933" : "#FFFFFF"}
                      strokeWidth={isSel ? 4 : 2.5}
                      opacity={isSel ? 1 : 0.86}
                    />
                    <text x={poly.cx} y={poly.cy - 6} textAnchor="middle" fill="#FFFFFF" fontSize="12" fontWeight="700">
                      {dist}
                    </text>
                    <text x={poly.cx} y={poly.cy + 10} textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="600">
                      {info ? info.ravi_score.toFixed(4) : "—"}
                    </text>
                    <text x={poly.cx} y={poly.cy + 23} textAnchor="middle" fill="#FFFFFF" fontSize="9.5" opacity={0.95}>
                      ({info ? info.risk_category : ""})
                    </text>
                  </g>
                );
              })}
            </svg>

            <div className="space-y-2 text-xs shrink-0">
              <div className="font-bold text-[#102A38] mb-1">Vulnerability (RAVI)</div>
              <div className="flex items-center gap-2"><span className="w-3.5 h-3.5 rounded bg-[#DC4C41] inline-block" /> Very High / High (≥ 0.60)</div>
              <div className="flex items-center gap-2"><span className="w-3.5 h-3.5 rounded bg-[#EA8C2D] inline-block" /> Elevated High</div>
              <div className="flex items-center gap-2"><span className="w-3.5 h-3.5 rounded bg-[#E5A000] inline-block" /> Moderate (0.35–0.59)</div>
              <div className="flex items-center gap-2"><span className="w-3.5 h-3.5 rounded bg-[#16A37A] inline-block" /> Low (&lt; 0.35)</div>
            </div>
          </div>
        </ChartCard>

        <ChartCard title="Vulnerability Ranking (RAVI) &amp; District Stress Breakdown" subtitle="Click any district row to inspect its 6 normalized indicators">
          <div className="space-y-2.5 mt-1 mb-4">
            {data.district_rankings.map((r: any) => {
              const barColor = colorForRisk(r.risk_category, r.ravi_score, r.district);
              const isSel = selectedDist === r.district;
              return (
                <button
                  key={r.district}
                  type="button"
                  onClick={() => setSelectedDist(r.district)}
                  className={`w-full flex items-center gap-3 text-xs p-1.5 rounded-xl transition-all ${
                    isSel ? "bg-[#EAF8F3] ring-1 ring-[#16A37A]" : "hover:bg-[#F6F9FB]"
                  }`}
                >
                  <div className="w-28 font-bold text-left text-[#102A38] shrink-0">
                    {r.rank}. {r.district}
                  </div>
                  <div className="flex-1 h-3.5 bg-[#EDF2F5] rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full animate-bar-fill transition-all duration-500"
                      style={{ width: `${Math.max(4, r.ravi_score * 100)}%`, backgroundColor: barColor }}
                    />
                  </div>
                  <div className="w-14 text-right font-bold text-[#102A38]">{r.ravi_score.toFixed(4)}</div>
                </button>
              );
            })}
          </div>

          {/* Animated District Deep-Dive Strip */}
          <div className="p-3.5 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC]">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-[#102A38]">{activeDist.district} — Normalized Indicator Profile [0–1]</span>
              <RiskIndicator level={activeDist.risk_category} />
            </div>
            <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-[11px]">
              {Object.entries(activeDist.normalized_indicators).map(([key, val]: [string, any]) => (
                <div key={key}>
                  <div className="flex justify-between text-[#526673] mb-0.5">
                    <span className="capitalize">{key.replace(/_/g, " ")}</span>
                    <strong className="text-[#102A38]">{Number(val).toFixed(2)}</strong>
                  </div>
                  <div className="w-full h-2 bg-[#DCE6EC] rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{
                        width: `${Math.max(4, Number(val) * 100)}%`,
                        backgroundColor: Number(val) >= 0.65 ? "#DC4C41" : Number(val) >= 0.35 ? "#EA8C2D" : "#16A37A",
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </ChartCard>
      </div>

      {/* Row 2: Detailed Table + RAVI Bar Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard title="District-wise Agricultural Vulnerability Details" subtitle="Raw climate & synthetic agronomic indicators">
          <DataTable
            columns={["Rank", "District", "Annual_Rain_mm", "High_Drought_%", "Soil_Moist_%", "Yield_CV_%", "RAVI", "Risk"]}
            rows={data.district_rankings.map((r: any) => ({
              Rank: r.rank,
              District: r.district,
              Annual_Rain_mm: r.raw_indicators.mean_annual_rainfall_mm,
              "High_Drought_%": `${r.raw_indicators.high_drought_frequency_pct}%`,
              "Soil_Moist_%": `${r.raw_indicators.mean_soil_moisture_pct}%`,
              "Yield_CV_%": `${r.raw_indicators.yield_cv_pct_synthetic}%`,
              RAVI: r.ravi_score.toFixed(4),
              Risk: r.risk_category,
            }))}
          />
        </ChartCard>

        <ChartCard title="RAVI by District" subtitle="Visual composite score comparison">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.district_rankings} margin={{ top: 18, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="district" tick={{ fontSize: 11.5 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="ravi_score" name="RAVI Score" radius={[8, 8, 0, 0]}>
                  {data.district_rankings.map((r: any) => (
                    <Cell key={r.district} fill={colorForRisk(r.risk_category, r.ravi_score, r.district)} />
                  ))}
                  <LabelList dataKey="ravi_score" position="top" style={{ fontSize: 10.5, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <ChartCard title="Weight Sensitivity Analysis (4 Weighting Schemes)" subtitle="Verifies stability of district rankings under alternative weights (project-specific analytical index)">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {data.sensitivity_analysis.map((s: any) => (
              <div key={s.scheme} className="p-3.5 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC] text-xs">
                <div className="font-bold text-[#0E4A5C] mb-2">{s.scheme.replace(/_/g, " ")}</div>
                {s.ranking.map((r: any) => (
                  <div key={r.district} className="flex justify-between py-0.5">
                    <span>#{r.rank} {r.district}</span>
                    <strong>{r.score.toFixed(4)}</strong>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </ChartCard>
    </div>
  );
};

export const ScenarioSimulatorPage: React.FC = () => {
  const [params, setParams] = useState({
    district: "Solapur",
    month: 7,
    crop_name: "Bajra",
    rainfall_mm: 45,
    temperature_c: 31.0,
    humidity_pct: 52,
    soil_moisture_pct: 48,
    solar_radiation: 18.5,
    ndvi_proxy: 0.45,
  });
  const [res, setRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const simulate = async () => {
    setLoading(true);
    try {
      setRes(await api.runSimulation(params));
    } finally {
      setLoading(false);
    }
  };

  // Scenario stress curve comparing Baseline vs simulated perturbation steps
  const curveData = useMemo(() => {
    if (!res) return [];
    const baseP = (res.baseline.drought.probabilities.High || 0) * 100;
    const simP = (res.simulated.drought.probabilities.High || 0) * 100;
    const baseY = res.baseline.yield.predicted_yield_ton_ha;
    const simY = res.simulated.yield.predicted_yield_ton_ha;
    return [
      { step: "Baseline", high_drought_pct: Math.round(baseP * 10) / 10, yield_t_ha: baseY },
      { step: "50% Shift", high_drought_pct: Math.round(((baseP + simP) / 2) * 10) / 10, yield_t_ha: Math.round(((baseY + simY) / 2) * 1000) / 1000 },
      { step: "Simulated", high_drought_pct: Math.round(simP * 10) / 10, yield_t_ha: simY },
    ];
  }, [res]);

  return (
    <div>
      <PageHeader
        title="Climate Scenario Simulation Dashboard"
        subtitle="What-if model sensitivity analysis comparing historical District-Season baseline against hypothetical perturbations"
        badge="Sensitivity Simulation Only"
        icon={<Sliders className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm overflow-hidden">
          <div className="bg-[#163A4A] text-white px-5 py-3 text-sm font-bold flex items-center gap-2">
            <Sliders className="w-4 h-4 text-[#23B885]" /> Scenario Configuration
          </div>
          <div className="p-5 space-y-3">
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <div>
                <label className="block font-semibold text-[#526673] mb-1">District</label>
                <select value={params.district} onChange={(e) => setParams({ ...params, district: e.target.value })} className="w-full border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                  {DIST_LIST.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-[#526673] mb-1">Crop (Demo)</label>
                <select value={params.crop_name} onChange={(e) => setParams({ ...params, crop_name: e.target.value })} className="w-full border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
                  {CROP_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
            </div>
            <div className="text-xs space-y-2.5">
              <div>
                <div className="flex justify-between"><span>Month</span><strong>{params.month}</strong></div>
                <input type="range" min={1} max={12} value={params.month} onChange={(e) => setParams({ ...params, month: Number(e.target.value) })} className="w-full accent-[#0F8A74]" />
              </div>
              <div>
                <div className="flex justify-between"><span>Monthly Rainfall (mm)</span><strong>{params.rainfall_mm}</strong></div>
                <input type="range" min={0} max={500} step={5} value={params.rainfall_mm} onChange={(e) => setParams({ ...params, rainfall_mm: Number(e.target.value) })} className="w-full accent-[#0F8A74]" />
              </div>
              <div>
                <div className="flex justify-between"><span>Temperature (°C)</span><strong>{params.temperature_c}</strong></div>
                <input type="range" min={15} max={42} step={0.5} value={params.temperature_c} onChange={(e) => setParams({ ...params, temperature_c: Number(e.target.value) })} className="w-full accent-[#EA8C2D]" />
              </div>
              <div>
                <div className="flex justify-between"><span>Humidity (%)</span><strong>{params.humidity_pct}</strong></div>
                <input type="range" min={20} max={95} value={params.humidity_pct} onChange={(e) => setParams({ ...params, humidity_pct: Number(e.target.value) })} className="w-full accent-[#0F8A74]" />
              </div>
              <div>
                <div className="flex justify-between"><span>Soil Moisture (%)</span><strong>{params.soil_moisture_pct}</strong></div>
                <input type="range" min={35} max={98} value={params.soil_moisture_pct} onChange={(e) => setParams({ ...params, soil_moisture_pct: Number(e.target.value) })} className="w-full accent-[#0F8A74]" />
              </div>
              <div>
                <div className="flex justify-between"><span>NDVI Proxy (0–1)</span><strong>{params.ndvi_proxy}</strong></div>
                <input type="range" min={0.18} max={0.85} step={0.01} value={params.ndvi_proxy} onChange={(e) => setParams({ ...params, ndvi_proxy: Number(e.target.value) })} className="w-full accent-[#0F8A74]" />
              </div>
            </div>
            <button onClick={simulate} disabled={loading} className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold shadow-sm flex items-center justify-center gap-2 active:scale-[0.98] transition-all">
              <Play className="w-3.5 h-3.5" /> {loading ? "Running Simulation..." : "Run Simulation"}
            </button>
            <div className="pt-1 flex flex-wrap gap-1.5">
              {[
                { label: "Severe Dry", r: 18, t: 33.5, h: 40, sm: 45, n: 0.30 },
                { label: "Mild Stress", r: 55, t: 29.5, h: 58, sm: 55, n: 0.48 },
                { label: "Wet Monsoon", r: 190, t: 24.5, h: 82, sm: 84, n: 0.72 },
              ].map((pre) => (
                <button
                  key={pre.label}
                  type="button"
                  onClick={() => {
                    const next = { ...params, rainfall_mm: pre.r, temperature_c: pre.t, humidity_pct: pre.h, soil_moisture_pct: pre.sm, ndvi_proxy: pre.n };
                    setParams(next);
                  }}
                  className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-[#F6F9FB] border border-[#DCE6EC] text-[#102A38] hover:border-[#16A37A] hover:bg-[#EAF8F1] transition-colors"
                >
                  {pre.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {!res ? (
            <InsightCard
              title="Hypothetical Climate Perturbation Explorer"
              items={[
                "Configure climate parameters on the left and click Run Simulation to compare Baseline (2015–2022 District-Season mean) vs your perturbed scenario.",
                "Out-of-distribution bounds are checked automatically so extreme extrapolations are flagged.",
              ]}
            />
          ) : (
            <>
              {res.out_of_distribution_warnings?.length > 0 && (
                <InsightCard title="Out-of-Distribution Range Notice" items={res.out_of_distribution_warnings} />
              )}

              {/* 3 Side-by-Side Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="rounded-2xl border border-[#CFE2F7] bg-[#EEF6FD] p-4">
                  <div className="text-xs font-bold text-[#1D63B8] mb-2">Baseline ({res.context.district})</div>
                  <div className="mb-2"><RiskIndicator level={res.baseline.drought.predicted_severity} /></div>
                  <div className="text-xs space-y-1 text-[#102A38]">
                    <div>Rainfall: <strong>{res.baseline.monthly_inputs.Rainfall_mm} mm</strong></div>
                    <div>Temp: <strong>{res.baseline.monthly_inputs.Temperature_C} °C</strong></div>
                    <div>P(High Drought): <strong>{((res.baseline.drought.probabilities.High || 0) * 100).toFixed(1)}%</strong></div>
                    <div>Yield (Demo): <strong>{res.baseline.yield.predicted_yield_ton_ha} t/ha</strong></div>
                  </div>
                </div>

                <div className="rounded-2xl border border-[#F8DFB0] bg-[#FFF8EB] p-4">
                  <div className="text-xs font-bold text-[#C66A08] mb-2">Simulated Scenario</div>
                  <div className="mb-2"><RiskIndicator level={res.simulated.drought.predicted_severity} /></div>
                  <div className="text-xs space-y-1 text-[#102A38]">
                    <div>Rainfall: <strong>{res.simulated.monthly_inputs.Rainfall_mm} mm</strong></div>
                    <div>Temp: <strong>{res.simulated.monthly_inputs.Temperature_C} °C</strong></div>
                    <div>P(High Drought): <strong>{((res.simulated.drought.probabilities.High || 0) * 100).toFixed(1)}%</strong></div>
                    <div>Yield (Demo): <strong>{res.simulated.yield.predicted_yield_ton_ha} t/ha</strong></div>
                  </div>
                </div>

                <div className="rounded-2xl border border-[#C4E9D6] bg-[#EAF8F1] p-4">
                  <div className="text-xs font-bold text-[#0F7B5F] mb-2">Key Changes (Deltas)</div>
                  <div className="text-xs space-y-2 text-[#102A38] mt-3">
                    <div>
                      <span className="text-[#526673]">P(High) Shift:</span>{" "}
                      <strong className={res.deltas.high_drought_prob_change > 0 ? "text-[#C2413B]" : "text-[#0F7B5F]"}>
                        {res.deltas.high_drought_prob_change >= 0 ? "+" : ""}{(res.deltas.high_drought_prob_change * 100).toFixed(1)} pp
                      </strong>
                    </div>
                    <div>
                      <span className="text-[#526673]">Yield Shift (Demo):</span>{" "}
                      <strong className={res.deltas.yield_change_ton_ha < 0 ? "text-[#C2413B]" : "text-[#0F7B5F]"}>
                        {res.deltas.yield_change_ton_ha >= 0 ? "+" : ""}{res.deltas.yield_change_ton_ha} t/ha
                      </strong>
                    </div>
                    <div className="text-[11px] text-[#526673] pt-1">
                      {res.baseline.drought.predicted_severity} → {res.simulated.drought.predicted_severity}
                    </div>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <ChartCard title="High-Drought Probability Shift (%)" subtitle="Baseline vs Simulated transition">
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={curveData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                        <XAxis dataKey="step" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <ReferenceArea y1={60} y2={100} fill="#FDECEC" fillOpacity={0.5} />
                        <Line type="monotone" dataKey="high_drought_pct" name="P(High Drought) %" stroke="#DC4C41" strokeWidth={2.5} dot={{ r: 4 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title="Estimated Yield Trajectory (t/ha)" subtitle="Synthetic agronomic model sensitivity">
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={curveData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                        <XAxis dataKey="step" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} unit=" t" />
                        <Tooltip />
                        <Bar dataKey="yield_t_ha" name="Est. Yield (t/ha)" fill="#0F8A74" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export const ExplainableAIPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getGlobalXai(), []);
  const [showRawRules, setShowRawRules] = useState(false);

  if (loading) return <LoadingState label="Loading Explainable AI attributions..." />;
  if (error || !data) return <ErrorState message={error || "XAI unavailable"} onRetry={reload} />;

  const dImp = data.drought_classifier_permutation_importance || [];
  const yImp = data.yield_regressor_permutation_importance || [];
  const mlrCoefs = (data.mlr_linear_coefficients || []).slice(0, 8);

  const parsedRuleLines = String(data.cart_decision_rules || "")
    .split("\n")
    .filter((l: string) => l.includes("class:"))
    .slice(0, 8)
    .map((l: string) => {
      const cls = l.split("class:")[1]?.trim() || "Unknown";
      return { rule: l.replace(/[|]/g, "").replace("---", "").trim(), cls };
    });

  return (
    <div>
      <PageHeader
        title="Explainable AI (Global & Structural Interpretability)"
        subtitle="Permutation feature importance on unseen Test (2024–2025), MLR coefficients, and CART decision tree logic"
        badge="Importance ≠ Causation"
        icon={<Sparkles className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <MetricCard label="Top Drought Driver" value={dImp[0]?.feature || "—"} explanation={`Test F1 drop: ${dImp[0]?.importance_mean ?? 0}`} icon={<CloudRain className="w-5 h-5" />} tone="mint" />
        <MetricCard label="2nd Drought Driver" value={dImp[1]?.feature || "—"} explanation={`Test F1 drop: ${dImp[1]?.importance_mean ?? 0}`} icon={<Sparkles className="w-5 h-5" />} tone="blue" />
        <MetricCard label="Top Yield Driver" value={yImp[0]?.feature || "—"} explanation={`Test RMSE drop: ${yImp[0]?.importance_mean ?? 0}`} icon={<Sprout className="w-5 h-5" />} tone="amber" />
        <MetricCard label="CART Leaf Rules" value={parsedRuleLines.length} explanation="Extracted Gini decision paths" icon={<TrendingUp className="w-5 h-5" />} tone="lavender" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard title="Drought Classifier Permutation Importance" subtitle="Macro-F1 decrease on unseen Test (2024–2025)">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dImp} layout="vertical" margin={{ top: 5, right: 30, left: 10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={145} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0B2933", border: "none", borderRadius: 12, color: "#fff", fontSize: 12 }} />
                <Bar dataKey="importance_mean" name="Macro-F1 Drop" fill="#16A37A" radius={[0, 6, 6, 0]} animationDuration={700}>
                  <LabelList dataKey="importance_mean" position="right" style={{ fontSize: 10, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Yield Regressor Permutation Importance (Synthetic Demo)" subtitle="RMSE increase when feature is shuffled on Test (2024–2025)">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={yImp} layout="vertical" margin={{ top: 5, right: 30, left: 10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={145} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0B2933", border: "none", borderRadius: 12, color: "#fff", fontSize: 12 }} />
                <Bar dataKey="importance_mean" name="RMSE Increase" fill="#EA8C2D" radius={[0, 6, 6, 0]} animationDuration={700}>
                  <LabelList dataKey="importance_mean" position="right" style={{ fontSize: 10, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Multiple Linear Regression Top Standardized Coefficients" subtitle="Magnitude and sign of linear feature effects">
          <DataTable columns={["feature", "coefficient"]} rows={mlrCoefs} />
        </ChartCard>

        <ChartCard title="CART Decision Tree Terminal Leaves" subtitle="Clean summary of fitted Gini decision outcomes">
          <div className="flex justify-end mb-2">
            <button onClick={() => setShowRawRules(!showRawRules)} className="text-xs font-semibold text-[#0F7B5F] hover:underline">
              {showRawRules ? "Show Summary Badges" : "Show Full Tree Rules"}
            </button>
          </div>
          {showRawRules ? (
            <pre className="text-xs font-mono bg-[#0B2933] text-[#E6F4F0] p-4 rounded-xl overflow-x-auto max-h-64">
              {data.cart_decision_rules}
            </pre>
          ) : (
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              {parsedRuleLines.map((item: any, idx: number) => (
                <div key={idx} className="p-3 rounded-xl bg-[#F6F9FB] border border-[#DCE6EC] flex items-center justify-between">
                  <span className="font-semibold text-[#102A38]">Leaf Path #{idx + 1}</span>
                  <RiskIndicator level={item.cls} />
                </div>
              ))}
            </div>
          )}
        </ChartCard>
      </div>
    </div>
  );
};
