# DroughtLens AI — Project Plan & Six-Unit Syllabus Mapping

## 1. Research Questions

1. **RQ1 (Unit 3 - Hypothesis Testing):** Do monthly meteorological parameters and crop yields differ significantly across drought severity levels and Maharashtra districts?
2. **RQ2 (Unit 4 - Correlation & Regression):** How strongly are seasonal rainfall, temperature, relative humidity, and root-zone soil wetness correlated with drought severity and crop yield, and how accurately do linear, polynomial, and ensemble regression models estimate yield?
3. **RQ3 (Unit 5 - Association Rule Mining):** Which co-occurring meteorological and soil stress conditions form frequent patterns and high-lift association rules linked to agricultural stress?
4. **RQ4 (Unit 6 - Classification):** Which interpretable and ensemble classification models best predict relative drought severity levels from meteorological and soil indicators without target leakage, particularly maximizing High-severity recall?
5. **RQ5 (Regional Vulnerability & Simulation):** Which districts among Pune, Solapur, Ahilyanagar, Nashik, and Satara exhibit the highest composite Regional Agricultural Vulnerability Index (RAVI), and how do hypothetical climate perturbations alter estimated risk?

## 2. Unit-Wise Syllabus Mapping

| Unit | Syllabus Concept | Implementation Type | Target Module | Formula / Principle |
| :--- | :--- | :--- | :--- | :--- |
| **Unit 1** | DW Characteristics, 3-Tier Architecture, Metadata, ETL, OLTP vs OLAP | Core Practical + Architecture | `src/warehouse/etl_pipeline.py`, `database/schemas/warehouse_schema.sql` | Subject-oriented, Integrated, Time-variant, Non-volatile; Extract-Validate-Transform-Load-Verify |
| **Unit 1** | Centralized DW vs Distributed DW / Data Marts | Core Practical + Educational Demo | `src/warehouse/warehouse_manager.py` | District-based partitioned data marts (clearly labelled local simulation) |
| **Unit 2** | Star Schema, Snowflake Schema, Fact Constellation, Granularity | Core Practical + Educational Demo | `database/schemas/` | `Fact_Climate` (monthly grain), `Fact_Crop_Yield` (seasonal grain), shared `Dim_Region`, `Dim_Time` |
| **Unit 2** | Roll-up, Drill-down, Slice, Dice, Pivot | Core Practical (Interactive OLAP) | `src/olap/olap_engine.py` | SQL GROUP BY aggregations (`AVG`, `SUM`, `COUNT`) without summing rates/temperatures |
| **Unit 3** | Null/Alt Hypothesis, α, Critical Value, P-value, Z-test, T-test, Chi-square, F-test, ANOVA | Core Practical + Educational Demo | `src/statistics/hypothesis_tests.py` | $Z=(\bar{x}-\mu)/(\sigma/\sqrt{n})$, $t=(\bar{x}-\mu)/(s/\sqrt{n})$, $\chi^2=\sum(O-E)^2/E$, $F=MS_B/MS_W$ |
| **Unit 4** | Pearson $r$, Spearman $\rho$, Simple/Multiple/Polynomial/Logistic Regression, MAE/MSE/RMSE/$R^2$ | Core Practical + Numerical Demo | `src/correlation/`, `src/regression/` | Pearson $r$, Spearman $\rho$ (with tie handling), OLS, Ridge/Poly, Logistic sigmoid |
| **Unit 5** | Apriori ($C_k, L_k$, pruning), FP-Growth, ECLAT (TID-sets), Support/Confidence/Lift | Core Practical + Benchmark | `src/association/mining_engine.py` | $\text{Supp}(X\cup Y)$, $\text{Conf}=\text{Supp}(X\cup Y)/\text{Supp}(X)$, $\text{Lift}=\text{Conf}/\text{Supp}(Y)$ |
| **Unit 5** | DIC, Sampling, Partitioning, Hash-based, Multilevel Rules | Educational Demonstration | `src/association/educational_demos.py` | Isolated academic examples on subset transactions |
| **Unit 6** | Entropy, Information Gain, Gain Ratio, Gini, Weighted Gini, ID3, C4.5, CART, Confusion Matrix, Precision/Recall/F1 | Core Practical (CART + Ensembles) + Educational Demo (ID3/C4.5) | `src/classification/` | $H(S)=-\sum p_i\log_2 p_i$, $\text{Gini}=1-\sum p_i^2$, $\text{GainRatio}=IG/\text{SplitInfo}$ |
