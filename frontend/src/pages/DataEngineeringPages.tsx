import React, { useState } from "react";
import { Boxes, Calendar, Database, Download, Layers, MapPin, Play, Search, Share2 } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  ChartCard,
  DataTable,
  ErrorState,
  FormulaCard,
  InsightCard,
  LoadingState,
  MetricCard,
  PageHeader,
  exportRowsToCsv,
} from "../components/SharedUI";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { DISTRICTS, SEASONS } from "../types";

export const DatasetExplorerPage: React.FC = () => {
  const [dataset, setDataset] = useState<"climate" | "crop_yield">("climate");
  const [district, setDistrict] = useState("All");
  const [season, setSeason] = useState("All");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const summary = useApi(() => api.getDatasetSummary(), []);
  const records = useApi(
    () => api.getDatasetRecords({ dataset, district, season, search, page, page_size: 15 }),
    [dataset, district, season, search, page]
  );

  if (summary.loading) return <LoadingState label="Loading dataset dictionary & records..." />;
  if (summary.error) return <ErrorState message={summary.error} onRetry={summary.reload} />;

  const dictKey = dataset === "climate" ? "climate_monthly_raw.csv" : "crop_yield_seasonal_raw.csv";
  const dictMeta = summary.data?.data_dictionary?.datasets?.[dictKey];

  return (
    <div>
      <PageHeader
        title="Dataset Explorer & Data Dictionary"
        subtitle="Explore separate-grain NASA POWER monthly climate records (660) and synthetic seasonal crop yield demonstration records (385)"
        badge={dataset === "climate" ? "Real NASA POWER Data" : "Synthetic Agronomic Demo"}
        icon={<Database className="w-5 h-5" />}
        action={
          records.data?.records && (
            <button
              onClick={() => exportRowsToCsv(`droughtlens_${dataset}_page_${page}.csv`, records.data.records)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </button>
          )
        }
      />

      <div className="card-surface p-4 mb-5 flex flex-wrap items-center gap-3">
        <div className="flex rounded-xl border border-[#DCE6EC] overflow-hidden">
          <button
            onClick={() => { setDataset("climate"); setPage(1); }}
            className={`px-3 py-1.5 text-xs font-semibold ${dataset === "climate" ? "bg-[#0F8A74] text-white" : "bg-white text-[#102A38]"}`}
          >
            Climate Monthly (Real)
          </button>
          <button
            onClick={() => { setDataset("crop_yield"); setPage(1); }}
            className={`px-3 py-1.5 text-xs font-semibold ${dataset === "crop_yield" ? "bg-[#0F8A74] text-white" : "bg-white text-[#102A38]"}`}
          >
            Crop Yield Seasonal (Synthetic Demo)
          </button>
        </div>

        <select value={district} onChange={(e) => { setDistrict(e.target.value); setPage(1); }} className="text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5 bg-[#F8FAFC]">
          {DISTRICTS.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>

        <select value={season} onChange={(e) => { setSeason(e.target.value); setPage(1); }} className="text-xs border border-[#DCE6EC] rounded-xl px-2.5 py-1.5 bg-[#F8FAFC]">
          {SEASONS.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>

        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-3.5 h-3.5 text-[#5C707D] absolute left-2.5 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder="Search district, season, crop, year..."
            className="w-full pl-8 pr-3 py-1.5 text-xs border border-[#DCE6EC] rounded-xl"
          />
        </div>
      </div>

      <div className="card-surface p-4 mb-5">
        {records.loading ? (
          <LoadingState label="Fetching paginated dataset..." />
        ) : records.error ? (
          <ErrorState message={records.error} onRetry={records.reload} />
        ) : (
          <>
            <div className="flex items-center justify-between text-xs text-[#5C707D] mb-3">
              <span>Showing page {records.data.page} of {records.data.total_pages} ({records.data.total_records} matching records)</span>
              <div className="flex gap-2">
                <button disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))} className="px-2.5 py-1 border border-[#DCE6EC] rounded-lg disabled:opacity-40">
                  Previous
                </button>
                <button disabled={page >= records.data.total_pages} onClick={() => setPage((p) => p + 1)} className="px-2.5 py-1 border border-[#DCE6EC] rounded-lg disabled:opacity-40">
                  Next
                </button>
              </div>
            </div>
            <DataTable columns={records.data.columns} rows={records.data.records} maxRows={15} />
          </>
        )}
      </div>

      {dictMeta && (
        <ChartCard title={`Data Dictionary — ${dictKey}`} subtitle={`Grain: ${dictMeta.grain} | Source: ${dictMeta.source}`}>
          <DataTable
            columns={["Column", "Type", "Unit", "Description"]}
            rows={Object.entries(dictMeta.columns).map(([col, info]: [string, any]) => ({
              Column: col,
              Type: info.type,
              Unit: info.unit,
              Description: info.desc,
            }))}
          />
        </ChartCard>
      )}
    </div>
  );
};

export const DataQualityPage: React.FC = () => {
  const { data, loading, error, reload } = useApi(() => api.getDatasetQuality(), []);
  if (loading) return <LoadingState label="Loading data quality audit..." />;
  if (error || !data) return <ErrorState message={error || "Quality report unavailable"} onRetry={reload} />;

  const cAudit = data.climate_raw_audit;
  const outliers = Object.entries(cAudit.outlier_analysis || {}).map(([col, v]: [string, any]) => ({
    Feature: col,
    Mean: v.mean,
    Median: v.median,
    Q1: v.q1,
    Q3: v.q3,
    IQR: v.iqr,
    Lower_Bound: v.lower_bound,
    Upper_Bound: v.upper_bound,
    IQR_Outliers: v.iqr_outlier_count,
    Z_Outliers: v.zscore_outlier_count,
  }));

  const ed = data.educational_demonstrations;

  return (
    <div>
      <PageHeader
        title="Data Quality & Preprocessing Audit"
        subtitle="Missingness verification, grain-key duplicate detection, domain bounds, IQR & Z-score outlier analysis"
        badge="Valid Extremes Retained"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <MetricCard label="Climate Shape" value={`${cAudit.shape.rows} × ${cAudit.shape.columns}`} explanation={`Missing: ${cAudit.total_missing} | Grain Dups: ${cAudit.grain_duplicate_rows}`} icon={<Database className="w-5 h-5" />} tone="blue" />
        <MetricCard label="Crop Demo Shape" value={`${data.crop_raw_audit.shape.rows} × ${data.crop_raw_audit.shape.columns}`} explanation={`Missing: ${data.crop_raw_audit.total_missing} | Grain Dups: ${data.crop_raw_audit.grain_duplicate_rows}`} icon={<Layers className="w-5 h-5" />} tone="mint" />
        <div className="card-surface p-4 sm:col-span-2">
          <div className="text-xs text-[#5C707D] font-bold uppercase">Imputation &amp; Scaling Formulas</div>
          <div className="grid grid-cols-2 gap-2 mt-2 text-xs">
            <FormulaCard title="IQR Bounds" formula="IQR = Q3 - Q1; [Q1 - 1.5*IQR, Q3 + 1.5*IQR]" />
            <FormulaCard title="Scaling" formula="X'=(X-Xmin)/(Xmax-Xmin); Z=(X-μ)/σ" />
          </div>
        </div>
      </div>

      <div className="mb-5">
        <ChartCard title="IQR & Z-Score Outlier Audit (Climate Features)" subtitle="Extreme monsoon peaks and dry spells are scientifically valid and retained">
          <DataTable columns={["Feature", "Mean", "Median", "Q1", "Q3", "IQR", "Lower_Bound", "Upper_Bound", "IQR_Outliers", "Z_Outliers"]} rows={outliers} />
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <InsightCard
          title="Imputation & Scaling Verification"
          items={[
            `Sample Rainfall with Missing: [${ed.imputation_demo.sample_with_missing.map((v: any) => v ?? "NaN").join(", ")}]`,
            `Mean Imputed: ${ed.imputation_demo.mean_imputed} | Median Imputed: ${ed.imputation_demo.median_imputed} | Mode Imputed: ${ed.imputation_demo.mode_imputed}`,
            `Min-Max Normalized: [${ed.scaling_demo.minmax_normalized.join(", ")}]`,
            `Z-Score Standardized: [${ed.scaling_demo.zscore_standardized.join(", ")}]`,
          ]}
        />
        <ChartCard title="IQR Outlier Diagnostic Plot" subtitle="Generated by preprocessing pipeline">
          <img src="/static/figures/preprocessing_outliers_boxplot.png" alt="Outliers Boxplot" className="w-full rounded-xl border border-[#DCE6EC]" />
        </ChartCard>
      </div>
    </div>
  );
};

export const DataWarehousePage: React.FC = () => {
  const schema = useApi(() => api.getWarehouseSchema(), []);
  const etl = useApi(() => api.getWarehouseEtl(), []);
  const [schemaTab, setSchemaTab] = useState<"star" | "snowflake" | "constellation">("star");

  if (schema.loading || etl.loading) return <LoadingState label="Inspecting SQLite Data Warehouse..." />;
  if (schema.error || etl.error) return <ErrorState message={schema.error || etl.error || "Warehouse error"} />;

  const countsRows = Object.entries(schema.data.table_counts).map(([table, count]) => ({ Table: table, Row_Count: count }));

  return (
    <div>
      <PageHeader
        title="Unit 1 & 2 — Data Warehouse & Dimensional Modelling"
        subtitle="Three-Tier SQLite Architecture, Interactive Star/Snowflake/Constellation Schemas & Idempotent ETL"
        badge="Subject-Oriented • Integrated • Time-Variant • Non-Volatile"
        icon={<Boxes className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-5">
        <MetricCard label="Fact_Climate" value={schema.data.table_counts.Fact_Climate} unit="rows" explanation="Real monthly NASA POWER" icon={<Database className="w-5 h-5" />} tone="blue" />
        <MetricCard label="Fact_Crop_Yield" value={schema.data.table_counts.Fact_Crop_Yield} unit="rows" explanation="Seasonal synthetic demo" icon={<Layers className="w-5 h-5" />} tone="mint" />
        <MetricCard label="Districts" value={schema.data.table_counts.Dim_Region} unit="regions" explanation="Dim_Region dimension" icon={<MapPin className="w-5 h-5" />} tone="amber" />
        <MetricCard label="Years" value="2015–2025" unit="11 yrs" explanation="132 monthly Dim_Time" icon={<Calendar className="w-5 h-5" />} tone="lavender" />
        <MetricCard label="Schema Objects" value={Object.keys(schema.data.table_counts).length} unit="tables" explanation="Star + Snowflake + Audit" icon={<Boxes className="w-5 h-5" />} tone="slate" />
      </div>

      {/* Unit 1: Types of Data Warehouse */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-5">
        <div className="card-surface p-4 border-l-4 border-l-[#1E73BE]">
          <div className="text-xs font-bold uppercase text-[#1E73BE]">Type 1: Enterprise Data Warehouse (EDW)</div>
          <div className="text-sm font-bold text-[#102A38] mt-1">Centralized SQLite Warehouse</div>
          <p className="text-xs text-[#5C707D] mt-1">Unified subject-oriented, integrated, time-variant, non-volatile repository (`Fact_Climate` + `Fact_Crop_Yield`).</p>
        </div>
        <div className="card-surface p-4 border-l-4 border-l-[#EA8C2D]">
          <div className="text-xs font-bold uppercase text-[#C66A08]">Type 2: Operational Data Store (ODS)</div>
          <div className="text-sm font-bold text-[#102A38] mt-1">ETL Staging &amp; Validation Layer</div>
          <p className="text-xs text-[#5C707D] mt-1">Pre-warehouse staging (`climate_monthly_raw.csv`) validating bounds, duplicates, and rejected rows before load.</p>
        </div>
        <div className="card-surface p-4 border-l-4 border-l-[#16A37A]">
          <div className="text-xs font-bold uppercase text-[#0F7B5F]">Type 3: Data Marts</div>
          <div className="text-sm font-bold text-[#102A38] mt-1">Subject &amp; Zone Views</div>
          <p className="text-xs text-[#5C707D] mt-1">Focused analytical subsets (`Mart_Scarcity_Zone_Climate` and `Mart_Western_Transition_Climate`).</p>
        </div>
      </div>

      {/* Interactive Animated Schema Architecture + Live Query Explorer (No horizontal clipping!) */}
      <div className="card-surface p-5 mb-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-[15px] font-bold text-[#102A38]">Interactive Dimensional Schema Explorer</h3>
            <p className="text-xs text-[#5C707D]">Switch between Star, Snowflake, and Fact Constellation architectures with live SQL outputs</p>
          </div>
          <div className="flex gap-2">
            {[
              { id: "star", label: "Star Schema" },
              { id: "snowflake", label: "Snowflake Schema" },
              { id: "constellation", label: "Fact Constellation" },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setSchemaTab(t.id as any)}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                  schemaTab === t.id
                    ? "bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm"
                    : "bg-[#F3F6F9] text-[#102A38] hover:bg-[#E4ECF1]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        <div key={schemaTab} className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-center animate-page-enter">
          <div className="lg:col-span-5 bg-[#F6F9FB] border border-[#DCE6EC] rounded-xl p-4">
            {schemaTab === "star" && (
              <svg viewBox="0 0 380 220" className="w-full h-auto">
                <line x1="190" y1="110" x2="70" y2="42" stroke="#16A37A" strokeWidth="2" strokeDasharray="4 2" />
                <line x1="190" y1="110" x2="310" y2="42" stroke="#16A37A" strokeWidth="2" strokeDasharray="4 2" />
                <line x1="190" y1="110" x2="190" y2="185" stroke="#16A37A" strokeWidth="2" strokeDasharray="4 2" />
                <rect x="125" y="82" width="130" height="56" rx="10" fill="#163A4A" />
                <text x="190" y="106" textAnchor="middle" fill="#fff" fontSize="11" fontWeight="700">Fact_Climate</text>
                <text x="190" y="122" textAnchor="middle" fill="#94D5C0" fontSize="9">660 Monthly Rows</text>
                <rect x="15" y="18" width="110" height="40" rx="8" fill="#1E73BE" />
                <text x="70" y="42" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="600">Dim_Region (5)</text>
                <rect x="255" y="18" width="110" height="40" rx="8" fill="#0F8A74" />
                <text x="310" y="42" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="600">Dim_Time (132)</text>
                <rect x="130" y="168" width="120" height="40" rx="8" fill="#EA8C2D" />
                <text x="190" y="192" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="600">Dim_Drought (3)</text>
              </svg>
            )}
            {schemaTab === "snowflake" && (
              <svg viewBox="0 0 380 220" className="w-full h-auto">
                <line x1="80" y1="110" x2="180" y2="55" stroke="#1E73BE" strokeWidth="2" />
                <line x1="180" y1="55" x2="295" y2="35" stroke="#1E73BE" strokeWidth="2" />
                <line x1="180" y1="55" x2="295" y2="95" stroke="#1E73BE" strokeWidth="2" />
                <line x1="80" y1="110" x2="180" y2="165" stroke="#0F8A74" strokeWidth="2" />
                <line x1="180" y1="165" x2="295" y2="165" stroke="#0F8A74" strokeWidth="2" />
                <rect x="20" y="88" width="105" height="44" rx="8" fill="#163A4A" />
                <text x="72" y="114" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="700">Fact_Climate</text>
                <rect x="135" y="36" width="95" height="36" rx="8" fill="#1E73BE" />
                <text x="182" y="58" textAnchor="middle" fill="#fff" fontSize="9.5" fontWeight="600">Dim_Region_SF</text>
                <rect x="255" y="18" width="105" height="34" rx="8" fill="#4B92D6" />
                <text x="307" y="39" textAnchor="middle" fill="#fff" fontSize="9">Dim_State_SF</text>
                <rect x="255" y="76" width="105" height="34" rx="8" fill="#4B92D6" />
                <text x="307" y="97" textAnchor="middle" fill="#fff" fontSize="9">Dim_AgroZone_SF</text>
                <rect x="135" y="146" width="95" height="36" rx="8" fill="#0F8A74" />
                <text x="182" y="168" textAnchor="middle" fill="#fff" fontSize="9.5" fontWeight="600">Dim_Quarter_SF</text>
                <rect x="255" y="146" width="105" height="36" rx="8" fill="#2DB897" />
                <text x="307" y="168" textAnchor="middle" fill="#fff" fontSize="9">Dim_Year_SF</text>
              </svg>
            )}
            {schemaTab === "constellation" && (
              <svg viewBox="0 0 380 220" className="w-full h-auto">
                <line x1="85" y1="60" x2="190" y2="40" stroke="#16A37A" strokeWidth="2" />
                <line x1="295" y1="60" x2="190" y2="40" stroke="#16A37A" strokeWidth="2" />
                <line x1="85" y1="60" x2="190" y2="115" stroke="#1E73BE" strokeWidth="2" />
                <line x1="295" y1="60" x2="190" y2="115" stroke="#1E73BE" strokeWidth="2" />
                <line x1="295" y1="60" x2="295" y2="165" stroke="#EA8C2D" strokeWidth="2" />
                <rect x="20" y="36" width="120" height="48" rx="10" fill="#163A4A" />
                <text x="80" y="58" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="700">Fact_Climate</text>
                <text x="80" y="72" textAnchor="middle" fill="#94D5C0" fontSize="8.5">Monthly (660)</text>
                <rect x="240" y="36" width="120" height="48" rx="10" fill="#0F8A74" />
                <text x="300" y="58" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="700">Fact_Crop_Yield</text>
                <text x="300" y="72" textAnchor="middle" fill="#E6F4F0" fontSize="8.5">Seasonal (385)</text>
                <rect x="135" y="18" width="110" height="36" rx="8" fill="#1E73BE" />
                <text x="190" y="40" textAnchor="middle" fill="#fff" fontSize="9.5" fontWeight="600">Dim_Region</text>
                <rect x="135" y="98" width="110" height="36" rx="8" fill="#6342B5" />
                <text x="190" y="120" textAnchor="middle" fill="#fff" fontSize="9.5" fontWeight="600">Dim_Season_Time</text>
                <rect x="245" y="160" width="110" height="36" rx="8" fill="#EA8C2D" />
                <text x="300" y="182" textAnchor="middle" fill="#fff" fontSize="9.5" fontWeight="600">Dim_Crop (7)</text>
              </svg>
            )}
          </div>

          <div className="lg:col-span-7">
            {schemaTab === "star" && (
              <DataTable columns={["District_Name", "Season", "Avg_Rainfall_mm", "Avg_Drought_Index", "Months_Count"]} rows={schema.data.sample_outputs.star_schema} />
            )}
            {schemaTab === "snowflake" && (
              <DataTable columns={["Country_Name", "State_Name", "Agro_Zone_Name", "District_Name"]} rows={schema.data.sample_outputs.snowflake_schema} />
            )}
            {schemaTab === "constellation" && (
              <DataTable columns={["District_Name", "Year", "Season", "Mean_Monthly_Rainfall_mm", "Mean_Crop_Yield_ton_ha", "Crops_Count"]} rows={schema.data.sample_outputs.fact_constellation} />
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-4">
          <ChartCard title="Warehouse Table Counts" subtitle="SQLite database/warehouse.db">
            <DataTable columns={["Table", "Row_Count"]} rows={countsRows} maxRows={20} />
          </ChartCard>
        </div>

        <div className="lg:col-span-8 space-y-5">
          <ChartCard title="Warehouse Metadata Registry" subtitle="Star, Snowflake, Fact Constellation & Data Mart Views">
            <DataTable columns={["Object_Name", "Object_Type", "Schema_Role", "Grain_Desc"]} rows={schema.data.metadata} />
          </ChartCard>
          <ChartCard title="ETL Execution Audit Log (Idempotent Upsert)" subtitle="Extract -> Validate -> Transform -> Load -> Verify">
            <DataTable columns={["Log_ID", "Pipeline_Stage", "Target_Table", "Rows_Extracted", "Rows_Loaded", "Rows_Rejected", "Status"]} rows={etl.data.etl_logs} maxRows={8} />
          </ChartCard>
        </div>
      </div>
    </div>
  );
};

export const DistributedDwPage: React.FC = () => {
  const eda = useApi(() => api.getEda(), []);
  const schema = useApi(() => api.getWarehouseSchema(), []);

  if (eda.loading || schema.loading) return <LoadingState label="Loading Partitioned Data Marts..." />;
  if (eda.error || schema.error) return <ErrorState message={eda.error || schema.error || "Distributed DW unavailable"} />;

  const districts = eda.data?.district_summary || [];
  const scarcity = districts.filter((d: any) => d.District === "Solapur" || d.District === "Ahilyanagar");
  const western = districts.filter((d: any) => d.District === "Pune" || d.District === "Nashik" || d.District === "Satara");

  const partitionChart = [
    { Partition: "Mart_Scarcity_Zone (Solapur + Ahilyanagar)", Monthly_Rows: 264, Avg_Rain_mm: Math.round(scarcity.reduce((s: number, d: any) => s + d.Mean_Monthly_Rainfall_mm, 0) / Math.max(1, scarcity.length) * 10) / 10, Color: "#DC4C41" },
    { Partition: "Mart_Western_Transition (Pune + Nashik + Satara)", Monthly_Rows: 396, Avg_Rain_mm: Math.round(western.reduce((s: number, d: any) => s + d.Mean_Monthly_Rainfall_mm, 0) / Math.max(1, western.length) * 10) / 10, Color: "#16A37A" },
  ];

  return (
    <div>
      <PageHeader
        title="Distributed & Partitioned Data Marts (Unit 1 Simulation)"
        subtitle="Educational demonstration of horizontal district-zone partitioning vs centralized warehouse storage"
        badge="Local Partition Simulation"
        icon={<Share2 className="w-5 h-5" />}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
        <MetricCard label="Centralized Warehouse" value={schema.data.table_counts.Fact_Climate} unit="rows" explanation="Single unified Fact_Climate" icon={<Database className="w-5 h-5" />} tone="blue" />
        <MetricCard label="Scarcity Zone Mart" value={264} unit="rows" explanation="Solapur & Ahilyanagar partition" icon={<Share2 className="w-5 h-5" />} tone="rose" />
        <MetricCard label="Western Transition Mart" value={396} unit="rows" explanation="Pune, Nashik & Satara partition" icon={<Layers className="w-5 h-5" />} tone="mint" />
        <MetricCard label="Partition Key" value="Agro_Zone" explanation="Horizontal shard by climate regime" icon={<Boxes className="w-5 h-5" />} tone="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        <ChartCard title="Horizontal Partitioning Architecture" subtitle="Centralized Fact_Climate routed to two zone-specific SQL Data Mart views">
          <svg viewBox="0 0 420 200" className="w-full h-auto bg-[#F6F9FB] rounded-xl border border-[#DCE6EC] p-2">
            <line x1="210" y1="62" x2="110" y2="128" stroke="#DC4C41" strokeWidth="2.2" strokeDasharray="5 3" />
            <line x1="210" y1="62" x2="310" y2="128" stroke="#16A37A" strokeWidth="2.2" strokeDasharray="5 3" />
            <rect x="130" y="16" width="160" height="46" rx="10" fill="#163A4A" />
            <text x="210" y="37" textAnchor="middle" fill="#fff" fontSize="11" fontWeight="700">Centralized Fact_Climate</text>
            <text x="210" y="52" textAnchor="middle" fill="#94D5C0" fontSize="9">660 Monthly Observations</text>
            <rect x="20" y="128" width="180" height="52" rx="10" fill="#DC4C41" />
            <text x="110" y="150" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="700">Mart_Scarcity_Zone</text>
            <text x="110" y="166" textAnchor="middle" fill="#FDECEC" fontSize="9">Solapur + Ahilyanagar (264 rows)</text>
            <rect x="220" y="128" width="180" height="52" rx="10" fill="#16A37A" />
            <text x="310" y="150" textAnchor="middle" fill="#fff" fontSize="10" fontWeight="700">Mart_Western_Transition</text>
            <text x="310" y="166" textAnchor="middle" fill="#EAF8F1" fontSize="9">Pune + Nashik + Satara (396 rows)</text>
          </svg>
        </ChartCard>

        <ChartCard title="Partition Mean Monthly Rainfall Comparison (mm)" subtitle="Clear hydrological contrast captured by agro-climatic partitioning">
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={partitionChart} margin={{ top: 20, right: 20, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E4ECF1" />
                <XAxis dataKey="Partition" tick={{ fontSize: 10.5 }} />
                <YAxis tick={{ fontSize: 11 }} unit=" mm" />
                <Tooltip />
                <Bar dataKey="Avg_Rain_mm" name="Mean Monthly Rain (mm)" radius={[8, 8, 0, 0]}>
                  {partitionChart.map((p) => <Cell key={p.Partition} fill={p.Color} />)}
                  <LabelList dataKey="Avg_Rain_mm" position="top" style={{ fontSize: 11, fontWeight: 700, fill: "#102A38" }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Mart_Scarcity_Zone_Climate Profile" subtitle="WHERE District_Name IN ('Solapur', 'Ahilyanagar')">
          <DataTable columns={["District", "Mean_Monthly_Rainfall_mm", "Mean_Temperature_C", "Mean_Soil_Moisture_pct", "High_Drought_Pct"]} rows={scarcity} />
        </ChartCard>
        <ChartCard title="Mart_Western_Transition_Climate Profile" subtitle="WHERE District_Name IN ('Pune', 'Nashik', 'Satara')">
          <DataTable columns={["District", "Mean_Monthly_Rainfall_mm", "Mean_Temperature_C", "Mean_Soil_Moisture_pct", "High_Drought_Pct"]} rows={western} />
        </ChartCard>
      </div>
    </div>
  );
};
