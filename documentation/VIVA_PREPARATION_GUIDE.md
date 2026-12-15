# DroughtLens AI — Academic Viva Preparation Guide

## Unit 1: Data Warehousing
- **Q: What are the four characteristics of a Data Warehouse?**  
  **A:** Subject-oriented (organized around climate & crop vulnerability rather than daily transactions), Integrated (standardized district names, units, and seasons across datasets), Time-variant (11-year historical series 2015–2025), and Non-volatile (idempotent ETL loads historical snapshots rather than overwriting operational rows randomly).
- **Q: How did you prevent duplicate loading in your ETL?**  
  **A:** Every dimension and fact table enforces `UNIQUE` natural grain keys (`(Region_ID, Time_ID)` for `Fact_Climate`, `(Region_ID, Season_Time_ID, Crop_ID)` for `Fact_Crop_Yield`) combined with `ON CONFLICT DO UPDATE` / `INSERT OR IGNORE`, verified by `ETL_Log` showing `0` newly inserted duplicates on re-runs.

## Unit 2: Dimensional Modelling & OLAP
- **Q: Why did you use a Fact Constellation instead of merging monthly climate and seasonal yield into one flat table?**  
  **A:** Climate is observed monthly (`660` rows) while crop yield is harvested seasonally (`385` rows). Duplicating seasonal yield across monthly rows treats repeated yield values as independent observations and inflates sample size. Fact Constellation keeps separate grains in `Fact_Climate` and `Fact_Crop_Yield`, joined cleanly via conformed `Dim_Region` and `Dim_Season_Time`.
- **Q: Why does your OLAP engine block `SUM(Temperature_C)` or `SUM(Crop_Yield_ton_ha)`?**  
  **A:** Temperature, humidity percentages, indices, and yield-per-hectare rates are non-additive measures. Summing them across months produces physically meaningless totals; `AVG` is scientifically required.

## Unit 3: Statistical Hypothesis Testing
- **Q: Why report Kruskal-Wallis alongside One-Way ANOVA?**  
  **A:** Classical ANOVA assumes normal residuals and equal group variances (homoscedasticity). When Shapiro-Wilk ($p=0.0042$) or Levene's test ($p<0.001$) indicates assumption violations, Kruskal-Wallis provides a distribution-free rank verification. Both tests strongly reject $H_0$ ($p < 10^{-22}$).
- **Q: If $p > 0.05$, does failing to reject $H_0$ prove $H_0$ is true?**  
  **A:** No. It only indicates insufficient statistical evidence against $H_0$ at significance level $\alpha = 0.05$.

## Unit 4: Correlation & Regression
- **Q: What is the difference between Pearson $r$ and Spearman $\rho$?**  
  **A:** Pearson measures linear correlation on raw values, whereas Spearman measures monotonic association on ranks (using average ranks for ties). Both confirm association, never causation.
- **Q: Why did VIF flag `Temperature_C`, `Temp_Max_C`, and `Temp_Min_C`?**  
  **A:** Mean temperature is mechanically bounded by daily min and max temperatures, creating extreme multicollinearity ($\text{VIF} > 100$). Removing `Temp_Max_C` and `Temp_Min_C` reduces VIF below `5`.
- **Q: Why wasn't Logistic Regression used for crop yield?**  
  **A:** Crop yield is a continuous variable (`tonnes/ha`), whereas Logistic Regression models class probabilities via the sigmoid function $P(Y=1) = 1/(1+e^{-z})$. Thus Logistic Regression is applied only to binary High-drought classification.

## Unit 5: Association Rule Mining
- **Q: How do Apriori, FP-Growth, and ECLAT differ?**  
  **A:** Apriori scans horizontal transactions iteratively using candidate generation and anti-monotone pruning ($C_k \to L_k$). FP-Growth compresses transactions into a prefix tree (FP-tree) without candidate generation. ECLAT uses vertical TID-sets and computes support by intersecting transaction ID sets. All three return identical frequent itemset counts on identical thresholds.

## Unit 6: Classification & Scientific Validation
- **Q: How did you prevent target leakage in drought classification?**  
  **A:** `Drought_Severity_Label` is derived from `Drought_Index` tertiles fitted strictly on `2015–2022` training years. Therefore `Drought_Index`, `Drought_Severity_Code`, and `Rainfall_Anomaly_pct` are completely excluded from classifier inputs. The final Gradient Boosting model predicts severity solely from observable weather & soil variables (`Rainfall_mm`, `Temperature_C`, `Humidity_pct`, `Soil_Moisture_pct`, `Solar_Radiation_MJ_m2_day`, `Month`, `District`, `Season`), achieving `77.5%` accuracy and `82.14%` High-drought recall on unseen `2024–2025` observations.
- **Q: Why did you distinguish ID3/C4.5 from Scikit-learn's DecisionTreeClassifier?**  
  **A:** Scikit-learn implements binary CART (Gini or Entropy), not classic multi-way ID3 or C4.5 Gain Ratio. Exact ID3 (Entropy/Information Gain) and C4.5 (Gain Ratio) are implemented transparently in Python for educational verification.
