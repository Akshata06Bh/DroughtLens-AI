# DroughtLens AI — Dataset Provenance & Coverage Report

Generated UTC: 2026-12-15 19:04:39

## 1. Real-World Climate Dataset (`climate_monthly_raw.csv`)
- **Source:** NASA Prediction Of Worldwide Energy Resources (POWER) Agroclimatology (`AG`) Monthly API (MERRA-2 / GEOS-5 assimilation)
- **Endpoint:** `https://power.larc.nasa.gov/api/temporal/monthly/point`
- **License / Terms:** Open NASA Earth Science data (public domain / free for research and educational use)
- **Geographical Coverage:** 5 districts in Maharashtra, India (Pune, Solapur, Ahilyanagar, Nashik, Satara)
- **Temporal Coverage:** January 2015 – December 2025 (660 monthly records; 132 months per district)
- **Grain:** `District × Year × Month`
- **Is Synthetic:** `False` (100% actual NASA POWER monthly observations)
- **Unit Conversions Applied:**
  - `PRECTOTCORR` (`mm/day` monthly mean rate) × exact calendar days in `(Year, Month)` → `Rainfall_mm` (`mm/month`)
  - `GWETROOT` (fraction `0–1`) × 100 → `Soil_Moisture_pct` (`%`)

## 2. Synthetic Agronomic Demonstration Dataset (`crop_yield_seasonal_raw.csv`)
- **Grain:** `District × Year × Season × Crop_Name` (385 seasonal records)
- **Is Synthetic:** `True` (Separately labelled demonstration dataset)
- **Why Separate & Synthetic:** Unified official district-season-crop yield statistics covering all 5 districts through 2025 and MODIS NDVI tiles are not exposed via a single unauthenticated REST endpoint. Rather than fabricating real-world claims or duplicating annual yields onto monthly rows, `crop_yield_seasonal_raw.csv` is explicitly labelled synthetic (`Is_Synthetic=True`) and conditioned on real seasonal NASA POWER climate summaries for academic demonstration of Fact Constellation schemas, yield regression benchmarks, and RAVI.
