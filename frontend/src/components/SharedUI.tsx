import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Database,
  Download,
  Info,
  RotateCcw,
  ShieldAlert,
} from "lucide-react";
import { CROPS, DISTRICTS, GlobalFilters, SEASONS } from "../types";

export const AnimatedValue: React.FC<{ value: string | number }> = ({ value }) => {
  const [display, setDisplay] = useState<string>(String(value));

  useEffect(() => {
    const str = String(value);
    const match = str.match(/^(-?\d+(?:\.\d+)?)(.*)$/);
    if (!match) {
      setDisplay(str);
      return;
    }
    const target = parseFloat(match[1]);
    const suffix = match[2] || "";
    const decimals = (match[1].split(".")[1] || "").length;
    const duration = 480;
    const start = performance.now();
    let raf = 0;

    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      const curr = target * eased;
      setDisplay(`${curr.toFixed(decimals)}${suffix}`);
      if (p < 1) raf = requestAnimationFrame(tick);
      else setDisplay(str);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  return <>{display}</>;
};

export function exportRowsToCsv(filename: string, rows: Record<string, unknown>[]) {
  if (!rows || rows.length === 0) return;
  const headers = Object.keys(rows[0]);
  const csv = [
    headers.join(","),
    ...rows.map((r) =>
      headers
        .map((h) => {
          const val = r[h] ?? "";
          const s = String(val).replace(/"/g, '""');
          return s.includes(",") || s.includes('"') || s.includes("\n") ? `"${s}"` : s;
        })
        .join(",")
    ),
  ].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export const PageHeader: React.FC<{
  title: string;
  subtitle: string;
  badge?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
}> = ({ title, subtitle, badge, icon, action }) => (
  <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-5">
    <div className="flex items-start gap-3">
      {icon && (
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#0B2933] to-[#16A37A] text-white flex items-center justify-center shadow-sm shrink-0 mt-0.5 transition-transform duration-200 hover:scale-105">
          {icon}
        </div>
      )}
      <div>
        <div className="flex items-center gap-2.5 flex-wrap">
          <h1 className="text-2xl md:text-[26px] font-bold text-[#102A38] tracking-tight">{title}</h1>
          {badge && (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#E6F4F0] text-[#0F7B5F] border border-[#BEE5DA]">
              {badge}
            </span>
          )}
        </div>
        <p className="text-xs md:text-sm text-[#5C707D] mt-0.5">{subtitle}</p>
      </div>
    </div>
    {action && <div className="flex items-center gap-2 shrink-0">{action}</div>}
  </div>
);

export const FilterBar: React.FC<{
  filters: GlobalFilters;
  onChange: (next: GlobalFilters) => void;
  onReset: () => void;
  onExport?: () => void;
  showCrop?: boolean;
}> = ({ filters, onChange, onReset, onExport, showCrop = true }) => (
  <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-3.5 mb-5 flex flex-wrap items-end gap-3">
    <div>
      <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#5C707D] mb-1">District</label>
      <select
        value={filters.district}
        onChange={(e) => onChange({ ...filters, district: e.target.value })}
        className="text-xs md:text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC] text-[#102A38] focus:outline-none focus:border-[#16A37A] transition-colors"
      >
        {DISTRICTS.map((d) => (
          <option key={d} value={d}>{d === "All" ? "All Districts" : d}</option>
        ))}
      </select>
    </div>
    <div>
      <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#5C707D] mb-1">From Year</label>
      <select
        value={filters.yearStart}
        onChange={(e) => onChange({ ...filters, yearStart: Math.min(Number(e.target.value), filters.yearEnd) })}
        className="text-xs md:text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC] text-[#102A38]"
      >
        {Array.from({ length: 11 }, (_, i) => 2015 + i).map((y) => (
          <option key={y} value={y}>{y}</option>
        ))}
      </select>
    </div>
    <div>
      <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#5C707D] mb-1">To Year</label>
      <select
        value={filters.yearEnd}
        onChange={(e) => onChange({ ...filters, yearEnd: Math.max(Number(e.target.value), filters.yearStart) })}
        className="text-xs md:text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC] text-[#102A38]"
      >
        {Array.from({ length: 11 }, (_, i) => 2015 + i).map((y) => (
          <option key={y} value={y}>{y}</option>
        ))}
      </select>
    </div>
    <div>
      <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#5C707D] mb-1">Season</label>
      <select
        value={filters.season}
        onChange={(e) => onChange({ ...filters, season: e.target.value })}
        className="text-xs md:text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC] text-[#102A38]"
      >
        {SEASONS.map((s) => (
          <option key={s} value={s}>{s === "All" ? "All Seasons" : s}</option>
        ))}
      </select>
    </div>
    {showCrop && (
      <div>
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#5C707D] mb-1">Crop (Demo)</label>
        <select
          value={filters.crop}
          onChange={(e) => onChange({ ...filters, crop: e.target.value })}
          className="text-xs md:text-sm border border-[#DCE6EC] rounded-xl px-3 py-2 bg-[#F8FAFC] text-[#102A38]"
        >
          {CROPS.map((c) => (
            <option key={c} value={c}>{c === "All" ? "All Crops" : c}</option>
          ))}
        </select>
      </div>
    )}
    <div className="flex items-center gap-2 ml-auto">
      <button
        onClick={onReset}
        className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl border border-[#DCE6EC] text-[#102A38] bg-white hover:bg-[#F3F6F9] active:scale-95 transition-all"
      >
        <RotateCcw className="w-3.5 h-3.5" /> Reset
      </button>
      {onExport && (
        <button
          onClick={onExport}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl bg-gradient-to-r from-[#0F8A74] to-[#17B890] text-white shadow-sm hover:opacity-95 active:scale-95 transition-all"
        >
          <Download className="w-3.5 h-3.5" /> Export CSV
        </button>
      )}
    </div>
  </div>
);

export type KpiTone = "blue" | "mint" | "amber" | "lavender" | "rose" | "slate";

const TONE_CLASSES: Record<KpiTone, { bg: string; border: string; iconBg: string; iconText: string; valueText: string }> = {
  blue: {
    bg: "bg-gradient-to-br from-[#EDF5FD] to-[#E3EFFB]",
    border: "border-[#CFE2F7]",
    iconBg: "bg-[#D6E8FA]",
    iconText: "text-[#1D63B8]",
    valueText: "text-[#102A38]",
  },
  mint: {
    bg: "bg-gradient-to-br from-[#EAF8F1] to-[#DFF3E9]",
    border: "border-[#C4E9D6]",
    iconBg: "bg-[#CBEEDB]",
    iconText: "text-[#0F7B5F]",
    valueText: "text-[#102A38]",
  },
  amber: {
    bg: "bg-gradient-to-br from-[#FFF7E8] to-[#FEF0D4]",
    border: "border-[#F8DFB0]",
    iconBg: "bg-[#FCE6BA]",
    iconText: "text-[#C66A08]",
    valueText: "text-[#102A38]",
  },
  lavender: {
    bg: "bg-gradient-to-br from-[#F3EFFB] to-[#EAE3F8]",
    border: "border-[#D7CCF0]",
    iconBg: "bg-[#E2D8F6]",
    iconText: "text-[#6342B5]",
    valueText: "text-[#102A38]",
  },
  rose: {
    bg: "bg-gradient-to-br from-[#FDEEEE] to-[#FBE3E3]",
    border: "border-[#F4C7C7]",
    iconBg: "bg-[#F8D1D1]",
    iconText: "text-[#DC4C41]",
    valueText: "text-[#9A2621]",
  },
  slate: {
    bg: "bg-gradient-to-br from-[#F4F7F9] to-[#EBF0F4]",
    border: "border-[#D6E0E8]",
    iconBg: "bg-[#DCE5EC]",
    iconText: "text-[#1E4A5F]",
    valueText: "text-[#102A38]",
  },
};

export const MetricCard: React.FC<{
  label: string;
  value: string | number;
  unit?: string;
  explanation: string;
  icon: React.ReactNode;
  accent?: "default" | "low" | "moderate" | "high";
  tone?: KpiTone;
}> = ({ label, value, unit, explanation, icon, accent = "default", tone }) => {
  const resolvedTone: KpiTone =
    tone ||
    (accent === "high"
      ? "rose"
      : accent === "moderate"
      ? "amber"
      : accent === "low"
      ? "mint"
      : "blue");
  const t = TONE_CLASSES[resolvedTone];

  return (
    <div className={`rounded-2xl border ${t.bg} ${t.border} p-4 shadow-sm flex items-start gap-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md`}>
      <div className={`w-11 h-11 rounded-xl ${t.iconBg} ${t.iconText} flex items-center justify-center shrink-0 mt-0.5`}>
        {icon}
      </div>
      <div className="min-w-0 flex-1">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#526673] truncate">{label}</div>
        <div className="mt-1 flex items-baseline gap-1.5 flex-wrap">
          <span className={`text-2xl lg:text-[26px] font-bold leading-none ${t.valueText}`}>
            <AnimatedValue value={value} />
          </span>
          {unit && <span className="text-xs font-semibold text-[#526673]">{unit}</span>}
        </div>
        <p className="text-[11px] text-[#526673] mt-1.5 leading-snug">{explanation}</p>
      </div>
    </div>
  );
};

export const ChartCard: React.FC<{
  title: string;
  subtitle?: string;
  rightBadge?: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}> = ({ title, subtitle, rightBadge, icon, children }) => (
  <div className="bg-white border border-[#DCE6EC] rounded-2xl shadow-sm p-4 md:p-5 flex flex-col transition-all duration-200 hover:shadow-md">
    <div className="flex items-start justify-between gap-2 mb-3">
      <div className="flex items-start gap-2">
        {icon && <span className="text-[#16A37A] mt-0.5">{icon}</span>}
        <div>
          <h3 className="text-[15px] font-bold text-[#102A38]">{title}</h3>
          {subtitle && <p className="text-xs text-[#5C707D] mt-0.5">{subtitle}</p>}
        </div>
      </div>
      {rightBadge && (
        <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[#F1F6F9] text-[#355263] border border-[#DCE6EC] shrink-0">
          {rightBadge}
        </span>
      )}
    </div>
    <div className="w-full flex-1">{children}</div>
  </div>
);

export const RiskIndicator: React.FC<{ level: string }> = ({ level }) => {
  const norm = level.toLowerCase();
  if (norm.includes("very high") || norm.includes("high")) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#FDECEC] text-[#DC4C41] border border-[#F5C2C0]">
        <ShieldAlert className="w-3.5 h-3.5 animate-pulse" /> {level.includes("High") ? level : "High Risk"}
      </span>
    );
  }
  if (norm.includes("mod")) {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#FEF6DF] text-[#9A6700] border border-[#F3D88B]">
        <AlertTriangle className="w-3.5 h-3.5" /> Moderate
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#EAF6EF] text-[#1E9E63] border border-[#BCE2CB]">
      <CheckCircle2 className="w-3.5 h-3.5" /> Low
    </span>
  );
};

export const FormulaCard: React.FC<{ title: string; formula: string; note?: string }> = ({ title, formula, note }) => (
  <div className="rounded-xl border border-[#DCE6EC] bg-[#F6F9FB] p-3">
    <div className="text-xs font-bold text-[#0E4A5C] uppercase tracking-wider">{title}</div>
    <div className="font-mono text-sm text-[#102A38] mt-1 break-words">{formula}</div>
    {note && <div className="text-xs text-[#5C707D] mt-1">{note}</div>}
  </div>
);

export const InsightCard: React.FC<{
  title: string;
  items: string[];
  tone?: "info" | "warning";
}> = ({ title, items, tone = "info" }) => (
  <div
    className={`rounded-2xl border p-4 shadow-sm transition-all duration-200 hover:shadow-md ${
      tone === "warning" ? "bg-[#FFFBEB] border-[#FDE68A]" : "bg-white border-[#DCE6EC]"
    }`}
  >
    <div className="flex items-center gap-2 text-sm font-bold text-[#102A38] mb-2">
      {tone === "warning" ? (
        <AlertTriangle className="w-4 h-4 text-[#EA8C2D]" />
      ) : (
        <Info className="w-4 h-4 text-[#16A37A]" />
      )}
      {title}
    </div>
    <ul className="space-y-1.5 text-xs text-[#1E3A47] list-disc pl-4">
      {items.map((it, idx) => (
        <li key={idx} className="leading-relaxed">{it}</li>
      ))}
    </ul>
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading analytical data..." }) => (
  <div className="space-y-4 animate-pulse">
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="h-24 rounded-2xl bg-white border border-[#DCE6EC] p-4 flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-[#E4ECF1]" />
          <div className="flex-1 space-y-2">
            <div className="h-3 w-20 bg-[#E4ECF1] rounded" />
            <div className="h-6 w-28 bg-[#DCE6EC] rounded" />
          </div>
        </div>
      ))}
    </div>
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <div className="h-64 rounded-2xl bg-white border border-[#DCE6EC]" />
      <div className="h-64 rounded-2xl bg-white border border-[#DCE6EC]" />
    </div>
    <p className="text-center text-xs font-medium text-[#5C707D]">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="rounded-2xl border border-[#F5C2C0] bg-[#FDECEC] p-5 flex items-start justify-between gap-4">
    <div className="flex items-start gap-3">
      <AlertCircle className="w-5 h-5 text-[#DC4C41] mt-0.5" />
      <div>
        <h4 className="text-sm font-semibold text-[#DC4C41]">Backend Data Unavailable</h4>
        <p className="text-xs text-[#102A38] mt-1">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button
        onClick={onRetry}
        className="px-3.5 py-1.5 text-xs font-semibold rounded-xl bg-[#DC4C41] text-white hover:opacity-90 active:scale-95 transition-all"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ message?: string }> = ({ message = "No matching records found for the current filter." }) => (
  <div className="bg-white border border-[#DCE6EC] rounded-2xl p-8 text-center">
    <Database className="w-7 h-7 text-[#16A37A] mx-auto mb-2" />
    <p className="text-sm text-[#5C707D]">{message}</p>
  </div>
);

export const DataTable: React.FC<{
  columns: string[];
  rows: Record<string, unknown>[];
  maxRows?: number;
}> = ({ columns, rows, maxRows = 50 }) => {
  if (!rows || rows.length === 0) return <EmptyState />;
  const shown = rows.slice(0, maxRows);
  return (
    <div className="overflow-x-auto border border-[#DCE6EC] rounded-xl">
      <table className="w-full text-left border-collapse text-xs">
        <thead className="bg-[#163A4A] text-white">
          <tr>
            {columns.map((c) => (
              <th key={c} className="px-3 py-2.5 font-semibold whitespace-nowrap">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#E6EEF2] bg-white">
          {shown.map((r, i) => (
            <tr key={i} className="hover:bg-[#EAF8F3]/60 transition-colors">
              {columns.map((c) => (
                <td key={c} className="px-3 py-2 text-[#102A38] whitespace-nowrap">
                  {String(r[c] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
