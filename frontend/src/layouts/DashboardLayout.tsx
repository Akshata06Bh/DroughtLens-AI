import React, { useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  Calendar,
  CheckCircle2,
  Database,
  Droplets,
  FlaskConical,
  GitBranch,
  GraduationCap,
  Home,
  Layers,
  Map as MapIcon,
  Menu,
  Network,
  PanelLeft,
  ScatterChart as ScatterIcon,
  Share2,
  Sliders,
  Sparkles,
  Sprout,
  Table2,
  TrendingUp,
  X,
} from "lucide-react";
import { NavPageId } from "../types";

interface NavGroup {
  group: string;
  items: { id: NavPageId; label: string; icon: React.ReactNode }[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    group: "OVERVIEW",
    items: [
      { id: "executive", label: "Executive Overview", icon: <Home className="w-4 h-4" /> },
    ],
  },
  {
    group: "DATA ENGINEERING",
    items: [
      { id: "data-explorer", label: "Data Explorer", icon: <Table2 className="w-4 h-4" /> },
      { id: "data-quality", label: "Data Quality & Preprocessing", icon: <CheckCircle2 className="w-4 h-4" /> },
      { id: "data-warehouse", label: "Data Warehouse", icon: <Database className="w-4 h-4" /> },
      { id: "distributed-dw", label: "Distributed & Streaming DW", icon: <Share2 className="w-4 h-4" /> },
      { id: "olap", label: "Dimensional Modelling & OLAP", icon: <Layers className="w-4 h-4" /> },
    ],
  },
  {
    group: "DATA SCIENCE ANALYTICS",
    items: [
      { id: "climate-analytics", label: "Climate Analytics", icon: <TrendingUp className="w-4 h-4" /> },
      { id: "statistical-analysis", label: "Statistical Analysis", icon: <Activity className="w-4 h-4" /> },
      { id: "correlation-analysis", label: "Correlation Analysis", icon: <ScatterIcon className="w-4 h-4" /> },
      { id: "regression-analysis", label: "Regression Analysis", icon: <BarChart3 className="w-4 h-4" /> },
      { id: "association-mining", label: "Association Rule Mining", icon: <Network className="w-4 h-4" /> },
      { id: "classification-analysis", label: "Classification Analysis", icon: <GitBranch className="w-4 h-4" /> },
    ],
  },
  {
    group: "PREDICTIVE INTELLIGENCE",
    items: [
      { id: "model-evaluation", label: "Model Evaluation", icon: <BarChart3 className="w-4 h-4" /> },
      { id: "drought-intelligence", label: "Drought Intelligence", icon: <Droplets className="w-4 h-4" /> },
      { id: "crop-yield-prediction", label: "Crop Yield Prediction", icon: <FlaskConical className="w-4 h-4" /> },
      { id: "explainable-ai", label: "Explainable AI", icon: <Sparkles className="w-4 h-4" /> },
      { id: "regional-vulnerability", label: "Regional Vulnerability", icon: <MapIcon className="w-4 h-4" /> },
      { id: "scenario-simulation", label: "Scenario Simulation", icon: <Sliders className="w-4 h-4" /> },
    ],
  },
  {
    group: "ACADEMIC & RESEARCH",
    items: [
      { id: "academic-findings", label: "Academic Findings & Reports", icon: <BookOpen className="w-4 h-4" /> },
    ],
  },
];

export const DashboardLayout: React.FC<{
  activePage: NavPageId;
  onSelectPage: (id: NavPageId) => void;
  apiHealthy: boolean | null;
  children: React.ReactNode;
}> = ({ activePage, onSelectPage, apiHealthy, children }) => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const renderSidebarContent = () => (
    <div className="flex flex-col h-full bg-[#0B2933] text-white">
      {/* Header matching uploaded sidebar */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-white/10 shrink-0">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="w-9 h-9 rounded-lg bg-[#16A37A] flex items-center justify-center text-white shadow-sm shrink-0">
            <Sprout className="w-5 h-5" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-[14px] font-bold tracking-tight text-white leading-tight">DroughtLens AI</div>
              <div className="text-[10.5px] text-[#94B3BD]">Climate &amp; Agricultural Intelligence</div>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex p-1.5 rounded-lg hover:bg-white/10 text-[#94B3BD]"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <PanelLeft className="w-4 h-4" />
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1 rounded-lg hover:bg-white/10 text-[#94B3BD]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Grouped Navigation in Exact Requested Sequence */}
      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-4">
        {NAV_GROUPS.map((g) => (
          <div key={g.group}>
            {!collapsed && (
              <div className="px-2.5 mb-1.5 text-[10px] font-semibold tracking-wider text-[#6D909C] uppercase">
                {g.group}
              </div>
            )}
            <div className="space-y-0.5">
              {g.items.map((item) => {
                const active = activePage === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onSelectPage(item.id);
                      setMobileOpen(false);
                    }}
                    title={item.label}
                    className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-[12.5px] font-medium transition-colors ${
                      active
                        ? "bg-[#16A37A] text-white shadow-sm font-semibold"
                        : "text-[#D4E4E9] hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    <span className="shrink-0 opacity-90">{item.icon}</span>
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Footer matching uploaded sidebar */}
      {!collapsed && (
        <div className="px-4 py-3 border-t border-white/10 flex items-center gap-2 text-xs text-[#C8DCE2] shrink-0">
          <GraduationCap className="w-4 h-4 text-[#94B3BD] shrink-0" />
          <span className="truncate">Data Science Research Platform</span>
        </div>
      )}
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F2F6F9]">
      {/* Desktop Sidebar */}
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? "w-16" : "w-64"}`}>
        <div className="sticky top-0 h-screen">{renderSidebarContent()}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full">{renderSidebarContent()}</div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-14 bg-white/95 backdrop-blur border-b border-[#DCE6EC] px-4 md:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-[#DCE6EC] text-[#102A38]"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="truncate text-xs text-[#5C707D]">
              <strong className="text-[#102A38] text-sm mr-2">DroughtLens AI</strong>
              Maharashtra Agricultural &amp; Climate Analytics (Academic Decision-Support System)
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <span className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-medium bg-[#F4F8FA] text-[#102A38] border border-[#DCE6EC]">
              <Calendar className="w-3.5 h-3.5 text-[#0F8A74]" /> Dataset Period: 2015–2025
            </span>
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-semibold border ${
                apiHealthy
                  ? "bg-[#EAF8F1] text-[#0F7B5F] border-[#BCE8D4]"
                  : "bg-[#FEF6DF] text-[#9A6700] border-[#F3D88B]"
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${apiHealthy ? "bg-[#15A87E]" : "bg-[#E5A000]"}`} />
              {apiHealthy ? "API & DW Live" : "Connecting"}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
