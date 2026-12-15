export type NavPageId =
  | "executive"
  | "data-explorer"
  | "data-quality"
  | "data-warehouse"
  | "distributed-dw"
  | "olap"
  | "climate-analytics"
  | "statistical-analysis"
  | "correlation-analysis"
  | "regression-analysis"
  | "association-mining"
  | "classification-analysis"
  | "model-evaluation"
  | "drought-intelligence"
  | "crop-yield-prediction"
  | "explainable-ai"
  | "regional-vulnerability"
  | "scenario-simulation"
  | "academic-findings";

export interface GlobalFilters {
  district: string;
  yearStart: number;
  yearEnd: number;
  season: string;
  crop: string;
}

export const DISTRICTS = ["All", "Pune", "Solapur", "Ahilyanagar", "Nashik", "Satara"] as const;
export const SEASONS = ["All", "Kharif", "Rabi", "Zaid"] as const;
export const CROPS = ["All", "Soybean", "Bajra", "Cotton", "Jowar", "Wheat", "Gram", "Groundnut"] as const;

export const DISTRICT_GEO: Record<string, { lat: number; lon: number }> = {
  Pune: { lat: 18.5204, lon: 73.8567 },
  Solapur: { lat: 17.6599, lon: 75.9064 },
  Ahilyanagar: { lat: 19.0948, lon: 74.748 },
  Nashik: { lat: 19.9975, lon: 73.7898 },
  Satara: { lat: 17.6805, lon: 74.0183 },
};
