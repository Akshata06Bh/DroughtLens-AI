
import React, { useMemo } from "react";
import {
  Activity,
  CloudRain,
  Droplets,
  Thermometer,
  Database,
  Sprout,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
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
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const DISTRICT_COLORS: Record<string, string> = {
  Ahilyanagar: "#EA8C2D",
  Nashik: "#16A37A",
  Pune: "#1E73BE",
  Satara: "#1E9E63",
  Solapur: "#DC4C41",
};

const TOOLTIP_STYLE = {
  backgroundColor: "#0B2933",
  border: "1px solid #163A4A",
  borderRadius: "12px",
  color: "#FFFFFF",
  fontSize: "12px",
};

export const DailyClimateAnalytics: React.FC = () => {
  const { data, loading, error, reload } = useApi(
    async () => {
      const [summary, eda] = await Promise.all([
        api.getDailySummary(),
        api.getDailyEda(),
      ]);

      return { summary, eda };
    },
    []
  );

  const annualData = useMemo(() => {
    if (!data?.eda?.annual_summary) return [];

    const grouped: Record<
      number,
      { Year: number; rainfall: number; temperature: number; count: number }
    > = {};

    for (const row of data.eda.annual_summary) {
      if (!grouped[row.Year]) {
        grouped[row.Year] = {
          Year: row.Year,
          rainfall: 0,
          temperature: 0,
          count: 0,
        };
      }

      grouped[row.Year].rainfall += row.Total_Rainfall_mm;
      grouped[row.Year].temperature += row.Mean_Temperature_C;
      grouped[row.Year].count += 1;
    }

    return Object.values(grouped)
      .sort((a, b) => a.Year - b.Year)
      .map((row) => ({
        Year: row.Year,
        Total_Rainfall_mm: Number(row.rainfall.toFixed(2)),
        Mean_Temperature_C: Number(
          (row.temperature / row.count).toFixed(2)
        ),
      }));
  }, [data]);

  const districtData = useMemo(() => {
    if (!data?.eda?.district_summary) return [];

    return data.eda.district_summary.map((row: any) => ({
      District: row.District,
      Total_Rainfall_mm: row.Total_Rainfall_mm,
    }));
  }, [data]);

  const seasonalData = useMemo(() => {
    if (!data?.eda?.seasonal_summary) return [];

    return data.eda.seasonal_summary.map((row: any) => ({
      Season: row.Season,
      Total_Rainfall_mm: row.Total_Rainfall_mm,
      Mean_Temperature_C: row.Mean_Temperature_C,
    }));
  }, [data]);

  if (loading) {
    return <LoadingState label="Loading Daily Climate Analytics..." />;
  }

  if (error || !data) {
    return (
      <ErrorState
        message={error || "Daily climate analytics unavailable"}
        onRetry={reload}
      />
    );
  }

  const summary = data.summary;
  const statistics = data.eda.daily_univariate_statistics;

  return (
    <div className="mt-8">
      <div className="mb-5">
        <div className="flex items-center gap-2 mb-1">
          <Database className="w-5 h-5 text-[#0F8A74]" />
          <h2 className="text-xl font-bold text-[#102A38]">
            Daily Climate Analytics
          </h2>
        </div>
        <p className="text-xs text-[#5C707D]">
          Analysis of daily NASA POWER climate observations across five
          Maharashtra districts from 2015 to 2025.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
        <MetricCard
          label="Daily Records"
          value={summary.total_records.toLocaleString("en-IN")}
          explanation={`${summary.total_columns} dataset columns`}
          icon={<Database className="w-5 h-5" />}
          tone="blue"
        />
        <MetricCard
          label="Average Daily Rainfall"
          value={`${summary.rainfall.average_daily_rainfall_mm} mm`}
          explanation="Mean rainfall per observation"
          icon={<CloudRain className="w-5 h-5" />}
          tone="mint"
        />
        <MetricCard
          label="Average Temperature"
          value={`${summary.temperature.average_temperature_c} °C`}
          explanation="Daily mean air temperature"
          icon={<Thermometer className="w-5 h-5" />}
          tone="amber"
        />
        <MetricCard
          label="Missing Values"
          value={summary.missing_values}
          explanation={`${summary.duplicate_district_date_records} duplicate district-date records`}
          icon={<Activity className="w-5 h-5" />}
          tone="lavender"
        />
      </div>

      <div className="bg-white border border-[#DCE6EC] rounded-2xl p-4 mb-5">
        <div className="flex flex-wrap justify-between gap-3 text-xs">
          <div>
            <p className="text-[#5C707D] mb-1">Observation period</p>
            <p className="font-bold text-[#102A38]">
              {summary.date_range.start} to {summary.date_range.end}
            </p>
          </div>

          <div>
            <p className="text-[#5C707D] mb-1">Districts covered</p>
            <p className="font-bold text-[#102A38]">
              {Object.keys(summary.district_wise_records).join(", ")}
            </p>
          </div>

          <div>
            <p className="text-[#5C707D] mb-1">Synthetic records</p>
            <p className="font-bold text-[#102A38]">
              {summary.synthetic_records}
            </p>
          </div>

          <div>
            <p className="text-[#5C707D] mb-1">Data source</p>
            <p className="font-bold text-[#102A38]">
              NASA POWER Agroclimatology
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mb-5">
        <ChartCard
          title="Annual Rainfall Trend"
          subtitle="Total annual rainfall across five districts (mm)"
          icon={<CloudRain className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={annualData}>
                <defs>
                  <linearGradient id="dailyRain" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1E73BE" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#1E73BE" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Year" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Area
                  type="monotone"
                  dataKey="Total_Rainfall_mm"
                  name="Total Rainfall (mm)"
                  stroke="#1E73BE"
                  strokeWidth={2.5}
                  fill="url(#dailyRain)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="District-wise Rainfall"
          subtitle="Total daily rainfall recorded in each district (mm)"
          icon={<Droplets className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={districtData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="District" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar
                  dataKey="Total_Rainfall_mm"
                  name="Total Rainfall (mm)"
                  radius={[7, 7, 0, 0]}
                >
                  {districtData.map((row: any) => (
                    <Cell
                      key={row.District}
                      fill={DISTRICT_COLORS[row.District] || "#0F8A74"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mb-5">
        <ChartCard
          title="Seasonal Rainfall Analysis"
          subtitle="Rainfall totals by agricultural season (mm)"
          icon={<Sprout className="w-4 h-4" />}
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={seasonalData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Season" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar
                  dataKey="Total_Rainfall_mm"
                  name="Total Rainfall (mm)"
                  fill="#16A37A"
                  radius={[7, 7, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          title="Daily Climate Statistics"
          subtitle="Descriptive statistics from all daily observations"
          icon={<Activity className="w-4 h-4" />}
        >
          <div className="space-y-3 text-xs">
            {[
              {
                label: "Average Humidity",
                value: `${statistics.Humidity_pct.mean.toFixed(2)}%`,
              },
              {
                label: "Average Soil Moisture",
                value: `${statistics.Soil_Moisture_pct.mean.toFixed(2)}%`,
              },
              {
                label: "Average Maximum Temperature",
                value: `${statistics.Temp_Max_C.mean.toFixed(2)} °C`,
              },
              {
                label: "Average Minimum Temperature",
                value: `${statistics.Temp_Min_C.mean.toFixed(2)} °C`,
              },
              {
                label: "Average Solar Radiation",
                value: `${statistics.Solar_Radiation_MJ_m2_day.mean.toFixed(2)} MJ/m²/day`,
              },
              {
                label: "Average 7-Day Rainfall",
                value: `${statistics.Rainfall_7Day_Sum_mm.mean.toFixed(2)} mm`,
              },
            ].map((item) => (
              <div
                key={item.label}
                className="flex justify-between items-center gap-3 p-3 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]"
              >
                <span className="text-[#5C707D]">{item.label}</span>
                <span className="font-bold text-[#102A38]">{item.value}</span>
              </div>
            ))}
          </div>
        </ChartCard>
      </div>

      <div className="bg-[#F0F8F6] border border-[#CDE8DE] rounded-2xl p-4 mb-5">
        <h3 className="text-sm font-bold text-[#102A38] mb-2">
          Key Daily Climate Insights
        </h3>
        <ul className="space-y-2 text-xs text-[#385766]">
          {data.eda.insights.map((insight: string, index: number) => (
            <li key={index} className="flex gap-2">
              <span className="font-bold text-[#0F8A74]">•</span>
              <span>{insight}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="bg-[#FFF9EC] border border-[#F1E1B9] rounded-2xl p-4">
        <p className="text-xs font-bold text-[#75551A] mb-1">
          Data Limitation
        </p>
        <p className="text-xs text-[#75551A] leading-relaxed">
          {summary.data_limitation}
        </p>
      </div>
    </div>
  );
};
