
import React, { useMemo, useState } from "react";
import { DailyClimateAnalytics } from "./DailyClimateAnalytics";
import {
  AlertTriangle,
  BarChart3,
  CloudRain,
  Droplets,
  Filter,
  RotateCcw,
  Sprout,
  Thermometer,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Pie,
  PieChart,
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
import { DISTRICTS, SEASONS } from "../types";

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

const SEV_COLORS: Record<string, string> = {
  Low: "#1E9E63",
  Moderate: "#E5A000",
  High: "#DC4C41",
};

type RegionalBar = {
  District: string;
  Avg_Drought_Index: number;
};

export const ClimateAnalyticsDashboard: React.FC = () => {
  const [draft, setDraft] = useState({
    district: "All",
    year: "All",
    season: "All",
  });

  const [applied, setApplied] = useState({
    district: "All",
    year: "All",
    season: "All",
  });

  const { data, loading, error, reload } = useApi(
    () =>
      api.getOverview({
        district: applied.district,
        year_start: applied.year === "All" ? 2015 : Number(applied.year),
        year_end: applied.year === "All" ? 2025 : Number(applied.year),
        season: applied.season,
      }),
    [applied.district, applied.year, applied.season]
  );

  const annualSeries = useMemo(() => {
    if (!data?.visualizations?.rainfall_trend) return [];

    const byYear: Record<
      number,
      {
        Year: number;
        rainSum: number;
        tempSum: number;
        cnt: number;
      }
    > = {};

    for (const r of data.visualizations.rainfall_trend) {
      if (!byYear[r.Year]) {
        byYear[r.Year] = {
          Year: r.Year,
          rainSum: 0,
          tempSum: 0,
          cnt: 0,
        };
      }

      byYear[r.Year].rainSum += r.Avg_Monthly_Rainfall_mm;
      byYear[r.Year].tempSum += r.Avg_Temperature_C;
      byYear[r.Year].cnt += 1;
    }

    return Object.values(byYear)
      .sort((a, b) => a.Year - b.Year)
      .map((y) => ({
        Year: y.Year,
        Avg_Rainfall_mm: Math.round((y.rainSum / y.cnt) * 10) / 10,
        Avg_Temperature_C: Math.round((y.tempSum / y.cnt) * 100) / 100,
      }));
  }, [data]);

  const regionalBars = useMemo<RegionalBar[]>(() => {
    if (!data?.visualizations?.rainfall_trend) return [];

    const acc: Record<string, { sum: number; cnt: number }> = {};

    for (const r of data.visualizations.rainfall_trend) {
      if (!acc[r.District]) {
        acc[r.District] = { sum: 0, cnt: 0 };
      }

      acc[r.District].sum += r.Avg_Drought_Index;
      acc[r.District].cnt += 1;
    }

    return Object.entries(acc)
      .map(([District, v]) => ({
        District,
        Avg_Drought_Index: Math.round((v.sum / v.cnt) * 100) / 100,
      }))
      .sort((a, b) => b.Avg_Drought_Index - a.Avg_Drought_Index);
  }, [data]);

  if (loading) {
    return <LoadingState label="Loading Climate Analytics..." />;
  }

  if (error || !data) {
    return (
      <ErrorState
        message={error || "Climate analytics unavailable"}
        onRetry={reload}
      />
    );
  }

  const k = data.kpis;

  const sevTotal =
    data.visualizations.severity_distribution.reduce(
      (s: number, r: any) => s + r.Count,
      0
    ) || 1;

  const sevMap: Record<string, number> = {};

  for (const r of data.visualizations.severity_distribution) {
    sevMap[r.Severity] = r.Count;
  }

  return (
    <div>
      <PageHeader
        title="Climate Analytics Dashboard"
        subtitle="Explore climate trends, drought patterns and regional comparisons across Maharashtra"
        icon={<BarChart3 className="w-5 h-5" />}
      />

      <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-3.5 mb-5 flex flex-wrap items-end gap-3">
        <div className="flex-1 min-w-[160px]">
          <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">
            District
          </label>
          <select
            value={draft.district}
            onChange={(e) =>
              setDraft({ ...draft, district: e.target.value })
            }
            className="w-full text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]"
          >
            {DISTRICTS.map((d) => (
              <option key={d} value={d}>
                {d === "All" ? "All Districts" : d}
              </option>
            ))}
          </select>
        </div>

        <div className="flex-1 min-w-[140px]">
          <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">
            Year
          </label>
          <select
            value={draft.year}
            onChange={(e) =>
              setDraft({ ...draft, year: e.target.value })
            }
            className="w-full text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]"
          >
            <option value="All">All Years</option>
            {Array.from({ length: 11 }, (_, i) => 2015 + i).map((y) => (
              <option key={y} value={String(y)}>
                {y}
              </option>
            ))}
          </select>
        </div>

        <div className="flex-1 min-w-[140px]">
          <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">
            Season
          </label>
          <select
            value={draft.season}
            onChange={(e) =>
              setDraft({ ...draft, season: e.target.value })
            }
            className="w-full text-xs border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC]"
          >
            {SEASONS.map((s) => (
              <option key={s} value={s}>
                {s === "All" ? "All Seasons" : s}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={() => setApplied(draft)}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-semibold shadow-sm"
        >
          <Filter className="w-3.5 h-3.5" />
          Apply Filters
        </button>

        <button
          onClick={() => {
            const def = {
              district: "All",
              year: "All",
              season: "All",
            };
            setDraft(def);
            setApplied(def);
          }}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[#DCE6EC] bg-white text-xs font-semibold text-[#102A38]"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
        <MetricCard
          label="Avg. Rainfall"
          value={`${k.avg_monthly_rainfall_mm} mm`}
          explanation={`Monthly mean (${k.total_climate_records} observations)`}
          icon={<CloudRain className="w-5 h-5" />}
          tone="blue"
        />
        <MetricCard
          label="Avg. Temperature"
          value={`${k.avg_temperature_c} °C`}
          explanation="NASA POWER 2-meter air temp"
          icon={<Thermometer className="w-5 h-5" />}
          tone="amber"
        />
        <MetricCard
          label="Avg. Soil Moisture"
          value={`${k.avg_soil_moisture_pct}%`}
          explanation="Root-zone soil wetness (0–100 cm)"
          icon={<Sprout className="w-5 h-5" />}
          tone="mint"
        />
        <MetricCard
          label="Avg. Drought Index"
          value={k.avg_drought_index}
          explanation={`${k.high_drought_pct}% High-drought months`}
          icon={<Droplets className="w-5 h-5" />}
          tone="lavender"
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mb-5">
        <ChartCard
          title="Rainfall Trend (Annual Average)"
          subtitle="Mean monthly rainfall (mm) per year"
          icon={<Droplets className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={annualSeries}>
                <defs>
                  <linearGradient id="caRain" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1E73BE" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#1E73BE" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Year" tick={{ fontSize: 11.5 }} />
                <YAxis tick={{ fontSize: 11.5 }} unit=" mm" />
                <Tooltip
                  contentStyle={DARK_TOOLTIP}
                  itemStyle={{ color: "#FFFFFF" }}
                />
                <Area
                  type="monotone"
                  dataKey="Avg_Rainfall_mm"
                  name="Mean Monthly Rain (mm)"
                  stroke="#1E73BE"
                  strokeWidth={2.5}
                  fill="url(#caRain)"
                  dot={{ r: 3.5 }}
                  activeDot={{ r: 6, fill: "#16A37A" }}
                  animationDuration={750}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="Temperature Trend (Annual Average)"
          subtitle="Mean 2m air temperature (°C) per year"
          icon={<Thermometer className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={annualSeries}>
                <defs>
                  <linearGradient id="caTemp" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#EA8C2D" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#EA8C2D" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Year" tick={{ fontSize: 11.5 }} />
                <YAxis
                  domain={["auto", "auto"]}
                  tick={{ fontSize: 11.5 }}
                  unit=" °C"
                />
                <Tooltip
                  contentStyle={DARK_TOOLTIP}
                  itemStyle={{ color: "#FFFFFF" }}
                />
                <Area
                  type="monotone"
                  dataKey="Avg_Temperature_C"
                  name="Mean Temp (°C)"
                  stroke="#EA8C2D"
                  strokeWidth={2.5}
                  fill="url(#caTemp)"
                  dot={{ r: 3.5 }}
                  activeDot={{ r: 6, fill: "#DC4C41" }}
                  animationDuration={750}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <ChartCard
          title="Drought Index Distribution"
          subtitle="Tertile classification across filtered observations"
          icon={<AlertTriangle className="w-4 h-4" />}
        >
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <div className="w-56 h-56 relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.visualizations.severity_distribution}
                    dataKey="Count"
                    nameKey="Severity"
                    cx="50%"
                    cy="50%"
                    innerRadius={56}
                    outerRadius={86}
                    paddingAngle={3}
                  >
                    {data.visualizations.severity_distribution.map(
                      (e: any) => (
                        <Cell
                          key={e.Severity}
                          fill={SEV_COLORS[e.Severity] || "#789C85"}
                        />
                      )
                    )}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>

              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <div className="text-xl font-bold text-[#102A38]">
                  {k.avg_drought_index}
                </div>
                <div className="text-[10px] text-[#5C707D] font-semibold uppercase">
                  Mean Index
                </div>
              </div>
            </div>

            <div className="flex-1 space-y-2.5 text-xs w-full">
              {["Low", "Moderate", "High"].map((lvl) => {
                const cnt = sevMap[lvl] || 0;
                const pct = ((cnt / sevTotal) * 100).toFixed(1);

                return (
                  <div
                    key={lvl}
                    className="flex items-center justify-between p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]"
                  >
                    <div className="flex items-center gap-2 font-semibold">
                      <span
                        className="w-3 h-3 rounded"
                        style={{ backgroundColor: SEV_COLORS[lvl] }}
                      />
                      <span>{lvl} Severity</span>
                    </div>
                    <span className="font-bold text-[#102A38]">
                      {pct}% ({cnt})
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </ChartCard>

        <ChartCard
          title="Regional Comparison (Average Drought Index)"
          subtitle="Comparison across selected Maharashtra districts"
          icon={<BarChart3 className="w-4 h-4" />}
        >
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={regionalBars}
                margin={{ top: 20, right: 12, left: 0, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="District" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 3]} tick={{ fontSize: 11.5 }} />
                <Tooltip
                  contentStyle={DARK_TOOLTIP}
                  itemStyle={{ color: "#FFFFFF" }}
                />
                <Bar
                  dataKey="Avg_Drought_Index"
                  name="Mean Drought Index"
                  radius={[8, 8, 0, 0]}
                  animationDuration={700}
                >
                  {regionalBars.map((e: RegionalBar) => (
                    <Cell
                      key={e.District}
                      fill={DISTRICT_COLORS[e.District] || "#0F8A74"}
                    />
                  ))}
                  <LabelList
                    dataKey="Avg_Drought_Index"
                    position="top"
                    style={{
                      fontSize: 11,
                      fontWeight: 700,
                      fill: "#102A38",
                    }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <DailyClimateAnalytics />
    </div>
  );
};
