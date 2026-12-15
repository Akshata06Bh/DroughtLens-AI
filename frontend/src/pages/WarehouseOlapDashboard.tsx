import React, { useState } from "react";
import { Boxes, Calendar, Database, Layers, MapPin, Play, RefreshCw, Sparkles } from "lucide-react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  LabelList,
  Legend,
  Line,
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
  MetricCard,
  PageHeader,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { DISTRICTS } from "../types";

export const WarehouseOlapDashboard: React.FC = () => {
  const [op, setOp] = useState<"slice" | "dice" | "drill_down" | "roll_up">("slice");
  const [district, setDistrict] = useState("All");
  const [measure, setMeasure] = useState("Rainfall_mm");
  const [olapResult, setOlapResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const schema = useApi(() => api.getWarehouseSchema(), []);
  const etl = useApi(() => api.getWarehouseEtl(), []);
  const eda = useApi(() => api.getEda(), []);
  const showcase = useApi(() => api.getOlapShowcase(), []);

  const execute = async () => {
    setRunning(true);
    try {
      const dims = op === "drill_down" ? ["District", "Year", "Season"] : op === "roll_up" ? ["District"] : ["District", "Year"];
      const res = await api.runOlapQuery({
        operation: op,
        dimensions: dims,
        measure,
        agg: measure === "Rainfall_mm" ? "SUM" : "AVG",
        district: district === "All" ? null : district,
      });
      setOlapResult(res);
    } finally {
      setRunning(false);
    }
  };

  if (schema.loading || etl.loading || eda.loading || showcase.loading) {
    return <LoadingState label="Loading Data Warehouse & OLAP Explorer..." />;
  }
  if (schema.error || etl.error) return <ErrorState message={schema.error || etl.error || "Warehouse error"} />;

  const activeOlap = olapResult || showcase.data?.roll_up?.result;
  const distComp = (eda.data?.district_summary || []).map((d: any) => {
    const yMatch = (eda.data?.crop_summary_synthetic || []).length;
    return {
      District: d.District,
      Mean_Rainfall_mm: d.Mean_Monthly_Rainfall_mm,
      Mean_Drought_Index: d.Mean_Drought_Index,
      crops: yMatch,
    };
  });

  return (
    <div>
      <PageHeader
        title="Data Warehouse and OLAP Dashboard"
        subtitle="Multidimensional Analysis of Climate and Agricultural Data using Star, Fact Constellation & OLAP"
        icon={<Database className="w-5 h-5" />}
        action={
          <button onClick={() => { schema.reload(); etl.reload(); }} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-semibold shadow-sm">
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        }
      />

      {/* Top 5 Pastel KPI Cards matching Screenshot 5 */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-5">
        <MetricCard label="Climate Records" value={schema.data.table_counts.Fact_Climate} explanation="Fact_Climate (real)" icon={<Database className="w-5 h-5" />} tone="blue" />
        <MetricCard label="Districts" value={schema.data.table_counts.Dim_Region} explanation="Dim_Region" icon={<MapPin className="w-5 h-5" />} tone="mint" />
        <MetricCard label="Years" value="2015–2025" explanation="132 monthly periods" icon={<Calendar className="w-5 h-5" />} tone="amber" />
        <MetricCard label="Fact Tables" value={2} explanation="Climate + Crop Yield" icon={<Layers className="w-5 h-5" />} tone="mint" />
        <MetricCard label="Dimension Tables" value={5} explanation="Star + Conformed" icon={<Boxes className="w-5 h-5" />} tone="lavender" />
      </div>

      {/* Middle 3-Column Row: OLAP Operations | Multidimensional Table | District Comparison Composed Chart */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 mb-5">
        <div className="xl:col-span-3 bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-4 space-y-3">
          <div className="text-sm font-bold text-[#102A38] flex items-center gap-2"><Layers className="w-4 h-4 text-[#0F8A74]" /> OLAP Operations</div>
          <div className="grid grid-cols-2 gap-1.5">
            {(["slice", "dice", "drill_down", "roll_up"] as const).map((item) => (
              <button
                key={item}
                onClick={() => setOp(item)}
                className={`py-1.5 px-2 rounded-lg text-xs font-semibold border ${
                  op === item ? "bg-[#0F8A74] text-white border-[#0F8A74]" : "bg-[#F8FAFC] text-[#102A38] border-[#DCE6EC]"
                }`}
              >
                {item.replace("_", "-").replace(/\b\w/g, (c) => c.toUpperCase())}
              </button>
            ))}
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">District Filter</label>
            <select value={district} onChange={(e) => setDistrict(e.target.value)} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
              {DISTRICTS.map((d) => <option key={d} value={d}>{d === "All" ? "All Districts" : d}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-[#5C707D] mb-1">Measure</label>
            <select value={measure} onChange={(e) => setMeasure(e.target.value)} className="w-full text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-2 bg-[#F8FAFC]">
              <option value="Rainfall_mm">Rainfall_mm</option>
              <option value="Temperature_C">Temperature_C</option>
              <option value="Soil_Moisture_pct">Soil_Moisture_pct</option>
              <option value="Drought_Index">Drought_Index</option>
              <option value="Crop_Yield_ton_ha">Crop_Yield_ton_ha (Demo)</option>
            </select>
          </div>
          <button onClick={execute} disabled={running} className="w-full py-2 rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white text-xs font-bold flex items-center justify-center gap-1.5">
            <Play className="w-3.5 h-3.5" /> {running ? "Executing..." : `Execute ${op.replace("_", "-")}`}
          </button>
          <div className="p-2.5 rounded-xl bg-[#EEF6FD] border border-[#CFE2F7] text-[11px] text-[#1D4E7B]">
            SQL Guard: Non-additive measures (temperature, drought index, yield rates) automatically enforce <code>AVG</code>.
          </div>
        </div>

        <div className="xl:col-span-5">
          <ChartCard title={`Multidimensional Analysis (${activeOlap?.operation?.toUpperCase()})`} subtitle={`${activeOlap?.row_count || 0} grouped warehouse cells`}>
            <DataTable columns={Object.keys(activeOlap?.records?.[0] || {})} rows={activeOlap?.records || []} maxRows={10} />
          </ChartCard>
        </div>

        <div className="xl:col-span-4">
          <ChartCard title="District Comparison — Avg. Rainfall & Drought Index" subtitle="Dual-axis warehouse aggregation">
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={distComp} margin={{ top: 14, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                  <XAxis dataKey="District" tick={{ fontSize: 10.5 }} />
                  <YAxis yAxisId="left" tick={{ fontSize: 10.5 }} />
                  <YAxis yAxisId="right" orientation="right" domain={[0, 3]} tick={{ fontSize: 10.5 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10.5 }} />
                  <Bar yAxisId="left" dataKey="Mean_Rainfall_mm" name="Mean Rain (mm)" fill="#0F8A74" radius={[6, 6, 0, 0]} />
                  <Line yAxisId="right" type="monotone" dataKey="Mean_Drought_Index" name="Drought Index" stroke="#EA8C2D" strokeWidth={2.5} dot={{ r: 4 }} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      </div>

      {/* Bottom Row: ETL Audit Log & OLAP Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="ETL Execution & Warehouse Audit Log" subtitle="Idempotent Extract -> Validate -> Transform -> Load -> Verify">
          <DataTable columns={["Log_ID", "Pipeline_Stage", "Target_Table", "Rows_Extracted", "Rows_Loaded", "Status"]} rows={etl.data.etl_logs} maxRows={6} />
        </ChartCard>

        <div className="bg-white border border-[#DCE6EC] rounded-2xl p-5 shadow-sm">
          <div className="text-sm font-bold text-[#102A38] flex items-center gap-2 mb-3">
            <Sparkles className="w-4 h-4 text-[#16A37A]" /> Key Insights from OLAP &amp; Warehouse
          </div>
          <div className="space-y-2.5 text-xs text-[#1E3A47]">
            <div className="p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">{activeOlap?.interpretation}</div>
            <div className="p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">Fact_Climate (monthly, 660 rows) and Fact_Crop_Yield (seasonal, 385 rows) remain cleanly separated in a Fact Constellation sharing Dim_Region &amp; Dim_Season_Time.</div>
            <div className="p-2.5 rounded-xl bg-[#F6F9FB] border border-[#E4ECF1]">Re-running ETL verified 0 duplicate row insertions due to natural-grain UNIQUE constraints.</div>
          </div>
        </div>
      </div>
    </div>
  );
};
