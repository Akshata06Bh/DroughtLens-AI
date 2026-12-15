import React, { useMemo } from "react";
import {
  AlertTriangle,
  BarChart3,
  CloudRain,
  Droplets,
  MapPin,
  Sprout,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartCard,
  ErrorState,
  LoadingState,
  MetricCard,
  PageHeader,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { DISTRICTS, GlobalFilters } from "../types";

const DISTRICT_COLORS: Record<string, string> = {
  Solapur: "#DC4C41",
  Ahilyanagar: "#EA8C2D",
  Pune: "#E5A000",
  Satara: "#1E9E63",
  Nashik: "#16A37A",
};

const DARK_TOOLTIP = {
  backgroundColor: "#0B2933",
  border: "1px solid #163A4A",
  borderRadius: "12px",
  color: "#FFFFFF",
  fontSize: "12px",
};

export const ExecutiveDashboard: React.FC<{
  filters: GlobalFilters;
  onChangeFilters: (f: GlobalFilters) => void;
  onResetFilters: () => void;
}> = ({ filters, onChangeFilters }) => {
  const { data, loading, error, reload } = useApi(
    () =>
      api.getOverview({
        district: filters.district,
        year_start: filters.yearStart,
        year_end: filters.yearEnd,
        season: filters.season,
        crop: filters.crop,
      }),
    [filters.district, filters.yearStart, filters.yearEnd, filters.season, filters.crop]
  );

  const annualAggregateTrend = useMemo(() => {
    if (!data?.visualizations?.rainfall_trend) return [];
    const byYear: Record<number, { Year: number; totalRain: number; count: number }> = {};
    for (const row of data.visualizations.rainfall_trend) {
      if (!byYear[row.Year]) byYear[row.Year] = { Year: row.Year, totalRain: 0, count: 0 };
      byYear[row.Year].totalRain += row.Total_Rainfall_mm;
      byYear[row.Year].count += 1;
    }
    return Object.values(byYear)
      .sort((a, b) => a.Year - b.Year)
      .map((y) => ({
        Year: y.Year,
        Annual_Rainfall_mm: Math.round((y.totalRain / y.count) * 10) / 10,
      }));
  }, [data]);

  const districtDroughtBar = useMemo(() => {
    if (!data?.visualizations?.rainfall_trend) return [];
    const acc: Record<string, { sum: number; cnt: number }> = {};
    for (const r of data.visualizations.rainfall_trend) {
      if (!acc[r.District]) acc[r.District] = { sum: 0, cnt: 0 };
      acc[r.District].sum += r.Avg_Drought_Index;
      acc[r.District].cnt += 1;
    }
    return Object.entries(acc)
      .map(([District, v]) => ({
        District,
        Mean_Drought_Index: Math.round((v.sum / v.cnt) * 100) / 100,
      }))
      .sort((a, b) => b.Mean_Drought_Index - a.Mean_Drought_Index);
  }, [data]);

  if (loading) return <LoadingState label="Loading Executive Overview..." />;
  if (error || !data) return <ErrorState message={error || "Overview unavailable"} onRetry={reload} />;

  const k = data.kpis;
  const highRiskDistricts = (data.visualizations.ravi_rankings || []).filter((r: any) => r.risk_category === "High");
  const topDistrict = districtDroughtBar[0];
  const topYieldDist = data.visualizations.district_yield_comparison_synthetic?.[0];

  return (
    <div>
      <PageHeader
        title="Executive Overview Dashboard"
        subtitle="Key insights on climate, drought severity and agricultural performance across Maharashtra"
        icon={<BarChart3 className="w-5 h-5" />}
        action={
          <div className="flex items-center gap-2.5 flex-wrap">
            <select
              value={filters.yearStart === 2015 && filters.yearEnd === 2025 ? "All" : `${filters.yearStart}-${filters.yearEnd}`}
              onChange={(e) => {
                if (e.target.value === "All") onChangeFilters({ ...filters, yearStart: 2015, yearEnd: 2025 });
                else if (e.target.value === "2015-2020") onChangeFilters({ ...filters, yearStart: 2015, yearEnd: 2020 });
                else onChangeFilters({ ...filters, yearStart: 2021, yearEnd: 2025 });
              }}
              className="text-xs font-medium border border-[#DCE6EC] rounded-xl px-3 py-2 bg-white text-[#102A38]"
            >
              <option value="All">All Years (2015 – 2025)</option>
              <option value="2015-2020">2015 – 2020</option>
              <option value="2021-2025">2021 – 2025</option>
            </select>
            <select
              value={filters.district}
              onChange={(e) => onChangeFilters({ ...filters, district: e.target.value })}
              className="text-xs font-medium border border-[#DCE6EC] rounded-xl px-3 py-2 bg-white text-[#102A38]"
            >
              {DISTRICTS.map((d) => (
                <option key={d} value={d}>{d === "All" ? "All Districts" : d}</option>
              ))}
            </select>
          </div>
        }
      />

      {/* Exact 4 Pastel KPI Cards matching Screenshot 3 */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
        <MetricCard
          label="Total Districts"
          value={k.districts_covered}
          explanation="Pune, Solapur, Ahilyanagar, Nashik, Satara"
          icon={<MapPin className="w-5 h-5" />}
          tone="blue"
        />
        <MetricCard
          label="Average Rainfall"
          value={`${k.avg_monthly_rainfall_mm} mm`}
          explanation={`Mean monthly rainfall across ${k.total_climate_records} records`}
          icon={<CloudRain className="w-5 h-5" />}
          tone="mint"
        />
        <MetricCard
          label="Drought-Affected Districts"
          value={highRiskDistricts.length}
          explanation={highRiskDistricts.map((d: any) => d.district).join(", ") || "None above 0.60 RAVI"}
          icon={<Sprout className="w-5 h-5" />}
          tone="amber"
        />
        <MetricCard
          label="Crop Yield Risk (Demo)"
          value={k.high_drought_pct >= 30 ? "High" : "Moderate"}
          explanation={`Avg yield ${k.avg_crop_yield_ton_ha} t/ha • ${k.high_drought_pct}% High-drought months`}
          icon={<AlertTriangle className="w-5 h-5" />}
          tone="lavender"
        />
      </div>

      {/* Row 1: Annual Rainfall Trend + Drought Severity by District */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mb-5">
        <ChartCard
          title="Annual Rainfall Trend (All Filtered Districts)"
          subtitle="Mean annual precipitation (mm/year) from NASA POWER observations"
          icon={<TrendingUp className="w-4 h-4" />}
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={annualAggregateTrend} margin={{ top: 14, right: 16, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="execRainGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1E73BE" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#1E73BE" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Year" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} unit=" mm" />
                <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                <Area
                  type="monotone"
                  dataKey="Annual_Rainfall_mm"
                  name="Annual Rainfall (mm)"
                  stroke="#1E73BE"
                  strokeWidth={2.5}
                  fill="url(#execRainGrad)"
                  dot={{ r: 3.5, fill: "#1E73BE" }}
                  activeDot={{ r: 6, fill: "#16A37A", stroke: "#fff", strokeWidth: 2 }}
                  animationDuration={750}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="Drought Severity by District"
          subtitle="Click any district bar to cross-filter the dashboard"
          rightBadge={filters.district !== "All" ? `Filtered: ${filters.district}` : "Interactive"}
          icon={<Droplets className="w-4 h-4" />}
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={districtDroughtBar} margin={{ top: 20, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="District" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} domain={[0, 3]} />
                <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                <Bar
                  dataKey="Mean_Drought_Index"
                  name="Average Drought Index"
                  radius={[8, 8, 0, 0]}
                  cursor="pointer"
                  animationDuration={700}
                  onClick={(barData: any) => {
                    const clicked = barData?.District;
                    if (clicked) {
                      onChangeFilters({
                        ...filters,
                        district: filters.district === clicked ? "All" : clicked,
                      });
                    }
                  }}
                >
                  {districtDroughtBar.map((entry) => (
                    <Cell
                      key={entry.District}
                      fill={DISTRICT_COLORS[entry.District] || "#16A37A"}
                      opacity={filters.district === "All" || filters.district === entry.District ? 1 : 0.35}
                    />
                  ))}
                  <LabelList dataKey="Mean_Drought_Index" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      {/* Row 2: Crop Yield Overview + Key Insights */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <ChartCard
          title="Crop Yield Overview (Synthetic Agronomic Demo)"
          subtitle="Average seasonal yield (tonnes/ha) & synthetic NDVI proxy by district"
          icon={<Sprout className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.visualizations.district_yield_comparison_synthetic} margin={{ top: 18, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="District" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={DARK_TOOLTIP} itemStyle={{ color: "#FFFFFF" }} />
                <Legend wrapperStyle={{ fontSize: 11.5 }} />
                <Bar dataKey="Avg_Yield_ton_ha" name="Average Yield (t/ha)" fill="#16A37A" radius={[6, 6, 0, 0]} animationDuration={700}>
                  <LabelList dataKey="Avg_Yield_ton_ha" position="top" style={{ fontSize: 10.5, fontWeight: 600, fill: "#102A38" }} />
                </Bar>
                <Bar dataKey="Avg_NDVI_Proxy" name="Mean NDVI Proxy" fill="#8CD9C0" radius={[6, 6, 0, 0]} animationDuration={700}>
                  <LabelList dataKey="Avg_NDVI_Proxy" position="top" style={{ fontSize: 10.5, fontWeight: 600, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Key Insights" subtitle="Derived directly from warehouse & model calculations" icon={<Target className="w-4 h-4" />}>
          <div className="space-y-2.5 mt-1 text-xs">
            <div className="flex items-center gap-3 p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">
              <span className="w-7 h-7 rounded-full bg-[#FDECEC] text-[#DC4C41] flex items-center justify-center shrink-0"><Droplets className="w-3.5 h-3.5" /></span>
              <div><strong>Highest Drought Risk:</strong> {topDistrict?.District} (Avg. DI: {topDistrict?.Mean_Drought_Index})</div>
            </div>
            <div className="flex items-center gap-3 p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">
              <span className="w-7 h-7 rounded-full bg-[#EAF8F1] text-[#0F7B5F] flex items-center justify-center shrink-0"><TrendingUp className="w-3.5 h-3.5" /></span>
              <div><strong>Highest Average Yield (Demo):</strong> {topYieldDist?.District} ({topYieldDist?.Avg_Yield_ton_ha} t/ha)</div>
            </div>
            <div className="flex items-center gap-3 p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">
              <span className="w-7 h-7 rounded-full bg-[#EEF6FD] text-[#1D63B8] flex items-center justify-center shrink-0"><CloudRain className="w-3.5 h-3.5" /></span>
              <div><strong>Classifier Performance (Test 2024–2025):</strong> {data.fixed_model_evaluation_summary.drought_classifier.selected_model} ({(data.fixed_model_evaluation_summary.drought_classifier.test_accuracy * 100).toFixed(1)}% Acc, {(data.fixed_model_evaluation_summary.drought_classifier.test_high_drought_recall * 100).toFixed(1)}% High Recall)</div>
            </div>
            <div className="flex items-center gap-3 p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">
              <span className="w-7 h-7 rounded-full bg-[#FFF7E8] text-[#C66A08] flex items-center justify-center shrink-0"><AlertTriangle className="w-3.5 h-3.5" /></span>
              <div><strong>Vulnerable Districts (RAVI):</strong> {highRiskDistricts.map((d: any) => `${d.district} (${d.ravi_score})`).join(", ") || "None"}</div>
            </div>
            <div className="flex items-center gap-3 p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">
              <span className="w-7 h-7 rounded-full bg-[#EAF8F1] text-[#0F7B5F] flex items-center justify-center shrink-0"><Sprout className="w-3.5 h-3.5" /></span>
              <div><strong>Analytical Takeaway:</strong> {data.research_insights.top_association_rule}</div>
            </div>
          </div>
        </ChartCard>
      </div>
    </div>
  );
};
