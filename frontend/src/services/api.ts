const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let msg = `API Error ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || err.message || msg;
    } catch {
      // keep status message
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<any>("/health"),
  getOverview: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== "All") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<any>(`/overview${suffix}`);
  },
  getDatasetSummary: () => request<any>("/dataset/summary"),
  getDatasetQuality: () => request<any>("/dataset/quality"),
  getDatasetRecords: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== "All") qs.set(k, String(v));
    });
    return request<any>(`/dataset/records?${qs.toString()}`);
  },
  getWarehouseSchema: () => request<any>("/warehouse/schema"),
  getWarehouseEtl: () => request<any>("/warehouse/etl-status"),
  runOlapQuery: (body: any) => request<any>("/olap/query", { method: "POST", body: JSON.stringify(body) }),
  getOlapShowcase: () => request<any>("/olap/showcase"),
  getEda: () => request<any>("/analytics/eda"),
  getStatSuite: () => request<any>("/statistics/suite"),
  runStatTest: (body: any) => request<any>("/statistics/test", { method: "POST", body: JSON.stringify(body) }),
  getCorrelationFull: () => request<any>("/correlation/full"),
  getRegression: () => request<any>("/regression/results"),
  getAssociationDefault: () => request<any>("/association/itemsets"),
  mineAssociation: (body: any) => request<any>("/association/rules", { method: "POST", body: JSON.stringify(body) }),
  getClassification: () => request<any>("/classification/results"),
  getModelsComparison: () => request<any>("/models/comparison"),
  predictDrought: (body: any) => request<any>("/predict/drought", { method: "POST", body: JSON.stringify(body) }),
  predictYield: (body: any) => request<any>("/predict/yield", { method: "POST", body: JSON.stringify(body) }),
  getVulnerability: () => request<any>("/vulnerability"),
  getGlobalXai: () => request<any>("/explainability/global"),
  runSimulation: (body: any) => request<any>("/simulation", { method: "POST", body: JSON.stringify(body) }),
  getLearningUnits: () => request<any>("/learning/units"),
  getReports: () => request<any>("/reports"),
};
