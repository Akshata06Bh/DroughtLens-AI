# DroughtLens AI — Technical & API Documentation

## 1. Database Schema Inventory (`database/warehouse.db`)

| Table / View | Type | Role | Grain / Purpose |
| :--- | :--- | :--- | :--- |
| `Dim_Region` | Table | Star & Constellation | 5 Maharashtra districts with WGS84 lat/lon & agro-zone |
| `Dim_Time` | Table | Star (Monthly) | 132 Year × Month rows (2015–2025) with Quarter & Season |
| `Dim_Season_Time` | Table | Conformed Dimension | 33 Year × Season rows linking Climate & Crop Yield |
| `Dim_Crop` | Table | Constellation | 7 crops across Kharif, Rabi, Zaid |
| `Dim_Drought` | Table | Star | 3 relative severity classes (Low, Moderate, High) |
| `Fact_Climate` | Fact | Star & Constellation | 660 real NASA POWER monthly climate observations |
| `Fact_Crop_Yield` | Fact | Constellation | 385 synthetic seasonal yield demonstration rows |
| `Dim_Country_SF`, `Dim_State_SF`, `Dim_AgroZone_SF`, `Dim_Region_SF`, `Dim_Year_SF`, `Dim_Quarter_SF`, `Dim_Month_SF` | Tables | Snowflake Demo | Normalized 3NF dimension hierarchy demonstration |
| `Mart_Scarcity_Zone_Climate`, `Mart_Western_Transition_Climate` | Views | Data Mart Demo | Local district-partitioned simulation views |
| `ETL_Log`, `ETL_Rejected_Rows`, `Warehouse_Metadata` | Tables | Governance | Idempotent ETL audit trail & metadata |

---

## 2. REST API Inventory (`/api/v1`)

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/v1/health` | GET | Warehouse DB & persisted joblib model readiness check |
| `/api/v1/overview` | GET | Filtered KPIs, rainfall trend, severity split, RAVI & fixed model metrics |
| `/api/v1/dataset/summary` | GET | Data dictionary, coverage & drought tertile thresholds |
| `/api/v1/dataset/quality` | GET | Missingness, grain duplicates, IQR/Z-score outlier report |
| `/api/v1/dataset/records` | GET | Searchable, sortable, paginated explorer (`climate` or `crop_yield`) |
| `/api/v1/warehouse/schema` | GET | Table counts, metadata & live Star/Snowflake/Constellation query outputs |
| `/api/v1/warehouse/metadata` | GET | Warehouse object metadata registry |
| `/api/v1/warehouse/etl-status` | GET | Recent `ETL_Log` & rejected row audit |
| `/api/v1/olap/query` | POST | Live parameterized Roll-up, Drill-down, Slice, Dice, Pivot SQL execution |
| `/api/v1/olap/showcase` | GET | Preconfigured 5-operation OLAP showcase |
| `/api/v1/analytics/eda` | GET | Univariate, district, seasonal & crop EDA summaries |
| `/api/v1/statistics/suite` | GET | Full Unit 3 Z/T/Chi-Square/F/ANOVA suite with Holm correction |
| `/api/v1/statistics/test` | POST | Interactive live hypothesis test on filtered SQLite warehouse |
| `/api/v1/correlation/pearson` | GET | Pearson matrix, p-values, VIF diagnostics & manual demo |
| `/api/v1/correlation/spearman` | GET | Spearman matrix, tie-corrected demo & Pearson comparison |
| `/api/v1/correlation/full` | GET | Combined correlation & VIF analytical payload |
| `/api/v1/regression/results` | GET | SLR, MLR, Polynomial (Deg 1–3), Logistic & Ensemble comparison |
| `/api/v1/association/itemsets` | GET | Default Apriori/FP-Growth/ECLAT results, FP-tree & educational demos |
| `/api/v1/association/rules` | POST | Live re-mining with custom Support, Confidence & Lift |
| `/api/v1/classification/results` | GET | 6-classifier benchmark, confusion matrix, CART rules & ID3/C4.5/CART demos |
| `/api/v1/models/comparison` | GET | Consolidated evaluation & leakage audit report |
| `/api/v1/predict/drought` | POST | Leakage-free monthly drought severity prediction + local explanation |
| `/api/v1/predict/yield` | POST | Seasonal synthetic crop yield prediction + local explanation |
| `/api/v1/vulnerability` | GET | District RAVI rankings, normalized indicators & sensitivity analysis |
| `/api/v1/explainability/global` | GET | Permutation importance, MLR coefficients & CART rules |
| `/api/v1/explainability/prediction` | POST | Individual prediction explanation |
| `/api/v1/simulation/bounds` | GET | Training min/max/mean input ranges for OOD detection |
| `/api/v1/simulation` | POST | Baseline vs perturbed What-If simulation with OOD warnings |
| `/api/v1/learning/units` | GET | Structured 6-unit interactive learning & viva payload |
| `/api/v1/reports` | GET | Provenance markdown, data quality summary & evaluation report |
