
"""
Phase 3: Reproducible & Idempotent ETL Pipeline.

Extract -> Validate -> Transform -> Load -> Verify.

Loads:
1. Monthly climate data into Fact_Climate.
2. Daily climate data into Fact_Daily_Climate.
3. Seasonal crop yield data into Fact_Crop_Yield.

Maintains separate daily and monthly data grains.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import (
    CLIMATE_PROCESSED_FILE,
    CLIMATE_DAILY_PROCESSED_FILE,
    COUNTRY,
    CROP_CATALOG,
    CROP_YIELD_PROCESSED_FILE,
    DISTRICT_COORDS,
    DROUGHT_SEVERITY_LABELS,
    METADATA_DIR,
    STATE,
)
from src.warehouse.warehouse_manager import WarehouseManager


def run_etl() -> dict:
    """Execute the complete ETL pipeline."""

    ts = datetime.now(timezone.utc).isoformat()

    wm = WarehouseManager()
    wm.initialize_schema()

    # ---------------------------------------------------------
    # 1. EXTRACT
    # ---------------------------------------------------------

    print("[START] Extracting datasets...")

    climate_df = pd.read_csv(CLIMATE_PROCESSED_FILE)
    daily_climate_df = pd.read_csv(CLIMATE_DAILY_PROCESSED_FILE)
    crop_df = pd.read_csv(CROP_YIELD_PROCESSED_FILE)

    print(f"[OK] Monthly climate records: {len(climate_df)}")
    print(f"[OK] Daily climate records: {len(daily_climate_df)}")
    print(f"[OK] Crop yield records: {len(crop_df)}")

    # ---------------------------------------------------------
    # 2. VALIDATE MONTHLY CLIMATE DATA
    # ---------------------------------------------------------

    valid_climate_mask = (
        climate_df["District"].isin(DISTRICT_COORDS.keys())
        & climate_df["Rainfall_mm"].notna()
        & (climate_df["Rainfall_mm"] >= 0)
        & climate_df["Temperature_C"].notna()
        & climate_df["Humidity_pct"].between(0, 100)
        & climate_df["Soil_Moisture_pct"].between(0, 100)
    )

    rejected_climate = climate_df[~valid_climate_mask]
    climate_valid = climate_df[valid_climate_mask].copy()

    # ---------------------------------------------------------
    # 3. VALIDATE DAILY CLIMATE DATA
    # ---------------------------------------------------------

    print("[START] Validating daily climate records...")

    daily_required_columns = [
        "District",
        "Date",
        "Year",
        "Month",
        "Day",
        "DayOfYear",
        "Season",
        "Rainfall_mm",
        "Temperature_C",
        "Temp_Max_C",
        "Temp_Min_C",
        "Humidity_pct",
        "Soil_Moisture_pct",
        "Solar_Radiation_MJ_m2_day",
        "Diurnal_Temp_Range_C",
        "Rainfall_7Day_Sum_mm",
        "Rainfall_30Day_Sum_mm",
        "Data_Source",
        "Is_Synthetic",
    ]

    missing_columns = [
        column
        for column in daily_required_columns
        if column not in daily_climate_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Daily climate dataset is missing columns: {missing_columns}"
        )

    daily_dates = pd.to_datetime(
        daily_climate_df["Date"],
        errors="coerce"
    )

    daily_valid_mask = (
        daily_climate_df["District"].isin(DISTRICT_COORDS.keys())
        & daily_dates.notna()
        & daily_climate_df["Rainfall_mm"].notna()
        & (daily_climate_df["Rainfall_mm"] >= 0)
        & daily_climate_df["Temperature_C"].notna()
        & daily_climate_df["Temp_Max_C"].notna()
        & daily_climate_df["Temp_Min_C"].notna()
        & daily_climate_df["Humidity_pct"].between(0, 100)
        & daily_climate_df["Soil_Moisture_pct"].between(0, 100)
        & daily_climate_df["Solar_Radiation_MJ_m2_day"].notna()
        & (daily_climate_df["Solar_Radiation_MJ_m2_day"] >= 0)
        & daily_climate_df["Diurnal_Temp_Range_C"].notna()
        & daily_climate_df["Rainfall_7Day_Sum_mm"].notna()
        & daily_climate_df["Rainfall_30Day_Sum_mm"].notna()
        & daily_climate_df["Data_Source"].notna()
        & daily_climate_df["Year"].notna()
        & daily_climate_df["Month"].notna()
        & daily_climate_df["Day"].notna()
        & daily_climate_df["DayOfYear"].notna()
        & daily_climate_df["Season"].notna()
    )

    # Reject duplicate District-Date records.
    duplicate_daily_mask = daily_climate_df.duplicated(
        subset=["District", "Date"],
        keep="first"
    )

    daily_valid_mask = daily_valid_mask & ~duplicate_daily_mask

    rejected_daily = daily_climate_df[~daily_valid_mask].copy()
    daily_climate_valid = daily_climate_df[daily_valid_mask].copy()

    # Store dates in a consistent YYYY-MM-DD format.
    daily_climate_valid["Observation_Date"] = (
        daily_dates[daily_valid_mask].dt.strftime("%Y-%m-%d")
    )

    print(f"[OK] Valid daily records: {len(daily_climate_valid)}")
    print(f"[OK] Rejected daily records: {len(rejected_daily)}")

    # ---------------------------------------------------------
    # 4. VALIDATE CROP YIELD DATA
    # ---------------------------------------------------------

    valid_crop_mask = (
        crop_df["District"].isin(DISTRICT_COORDS.keys())
        & (crop_df["Crop_Yield_ton_ha"] > 0)
        & (crop_df["Cultivated_Area_ha"] > 0)
    )

    rejected_crop = crop_df[~valid_crop_mask]
    crop_valid = crop_df[valid_crop_mask].copy()

    # ---------------------------------------------------------
    # 5. LOAD CLASSIFICATION METADATA
    # ---------------------------------------------------------

    thresholds_file = METADATA_DIR / "thresholds.json"

    thresholds = (
        json.loads(thresholds_file.read_text(encoding="utf-8"))
        if thresholds_file.exists()
        else {}
    )

    method_desc = thresholds.get(
        "method",
        "Analytical composite anomaly + moisture aridity index "
        "(train-set percentile tertiles)",
    )

    # ---------------------------------------------------------
    # 6. TRANSFORM AND LOAD INTO WAREHOUSE
    # ---------------------------------------------------------

    with wm.get_connection() as conn:

        # Log rejected monthly records.
        for _, row in rejected_climate.iterrows():
            conn.execute(
                """
                INSERT INTO ETL_Rejected_Rows
                (Run_Timestamp, Source_Dataset, Reason, Raw_Payload)
                VALUES (?, ?, ?, ?)
                """,
                (
                    ts,
                    "climate_monthly_processed",
                    "Failed range/domain validation",
                    row.to_json(),
                ),
            )

        # Log rejected daily records.
        for _, row in rejected_daily.iterrows():
            conn.execute(
                """
                INSERT INTO ETL_Rejected_Rows
                (Run_Timestamp, Source_Dataset, Reason, Raw_Payload)
                VALUES (?, ?, ?, ?)
                """,
                (
                    ts,
                    "climate_daily_processed",
                    "Failed range/domain/duplicate validation",
                    row.to_json(),
                ),
            )

        # Log rejected crop records.
        for _, row in rejected_crop.iterrows():
            conn.execute(
                """
                INSERT INTO ETL_Rejected_Rows
                (Run_Timestamp, Source_Dataset, Reason, Raw_Payload)
                VALUES (?, ?, ?, ?)
                """,
                (
                    ts,
                    "crop_yield_seasonal_processed",
                    "Failed range/domain validation",
                    row.to_json(),
                ),
            )

        # -----------------------------------------------------
        # LOAD COMMON DIMENSIONS
        # -----------------------------------------------------

        for district, info in DISTRICT_COORDS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Region
                (District_Name, State_Name, Country,
                 Latitude, Longitude, Agro_Zone)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    district,
                    STATE,
                    COUNTRY,
                    info["lat"],
                    info["lon"],
                    info["agro_zone"],
                ),
            )

        for _, row in climate_valid[
            ["Year", "Month", "Quarter", "Season", "Observation_Date"]
        ].drop_duplicates().iterrows():

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Time
                (Year, Month, Quarter, Season, Observation_Date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    int(row["Year"]),
                    int(row["Month"]),
                    row["Quarter"],
                    row["Season"],
                    row["Observation_Date"],
                ),
            )

        for _, row in climate_valid[
            ["Year", "Season"]
        ].drop_duplicates().iterrows():

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Season_Time
                (Year, Season)
                VALUES (?, ?)
                """,
                (int(row["Year"]), row["Season"]),
            )

        for season, crops in CROP_CATALOG.items():
            for entry in crops:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO Dim_Crop
                    (Crop_Name, Crop_Category, Primary_Season)
                    VALUES (?, ?, ?)
                    """,
                    (
                        entry["crop"],
                        entry["category"],
                        season,
                    ),
                )

        for code, label in DROUGHT_SEVERITY_LABELS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Drought
                (Severity_Label, Severity_Code, Classification_Method)
                VALUES (?, ?, ?)
                """,
                (label, int(code), method_desc),
            )

        # -----------------------------------------------------
        # SNOWFLAKE DIMENSIONS
        # -----------------------------------------------------

        conn.execute(
            """
            INSERT OR IGNORE INTO Dim_Country_SF (Country_Name)
            VALUES (?)
            """,
            (COUNTRY,),
        )

        country_id = conn.execute(
            """
            SELECT Country_ID FROM Dim_Country_SF
            WHERE Country_Name = ?
            """,
            (COUNTRY,),
        ).fetchone()[0]

        conn.execute(
            """
            INSERT OR IGNORE INTO Dim_State_SF
            (State_Name, Country_ID)
            VALUES (?, ?)
            """,
            (STATE, country_id),
        )

        state_id = conn.execute(
            """
            SELECT State_ID FROM Dim_State_SF
            WHERE State_Name = ?
            """,
            (STATE,),
        ).fetchone()[0]

        for district, info in DISTRICT_COORDS.items():

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_AgroZone_SF
                (Agro_Zone_Name)
                VALUES (?)
                """,
                (info["agro_zone"],),
            )

            az_id = conn.execute(
                """
                SELECT Agro_Zone_ID FROM Dim_AgroZone_SF
                WHERE Agro_Zone_Name = ?
                """,
                (info["agro_zone"],),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Region_SF
                (District_Name, State_ID, Agro_Zone_ID)
                VALUES (?, ?, ?)
                """,
                (district, state_id, az_id),
            )

        for _, row in climate_valid[
            ["Year", "Quarter", "Month", "Season"]
        ].drop_duplicates().iterrows():

            conn.execute(
                "INSERT OR IGNORE INTO Dim_Year_SF (Year) VALUES (?)",
                (int(row["Year"]),),
            )

            year_id = conn.execute(
                "SELECT Year_ID FROM Dim_Year_SF WHERE Year = ?",
                (int(row["Year"]),),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Quarter_SF
                (Quarter_Name, Year_ID)
                VALUES (?, ?)
                """,
                (row["Quarter"], year_id),
            )

            quarter_id = conn.execute(
                """
                SELECT Quarter_ID FROM Dim_Quarter_SF
                WHERE Quarter_Name = ? AND Year_ID = ?
                """,
                (row["Quarter"], year_id),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Month_SF
                (Month, Season, Quarter_ID)
                VALUES (?, ?, ?)
                """,
                (
                    int(row["Month"]),
                    row["Season"],
                    quarter_id,
                ),
            )

        # -----------------------------------------------------
        # FOREIGN KEY LOOKUP MAPS
        # -----------------------------------------------------

        region_map = {
            row["District_Name"]: row["Region_ID"]
            for row in conn.execute(
                "SELECT Region_ID, District_Name FROM Dim_Region"
            )
        }

        time_map = {
            (row["Year"], row["Month"]): row["Time_ID"]
            for row in conn.execute(
                "SELECT Time_ID, Year, Month FROM Dim_Time"
            )
        }

        season_time_map = {
            (row["Year"], row["Season"]): row["Season_Time_ID"]
            for row in conn.execute(
                "SELECT Season_Time_ID, Year, Season FROM Dim_Season_Time"
            )
        }

        drought_map = {
            row["Severity_Label"]: row["Drought_ID"]
            for row in conn.execute(
                "SELECT Drought_ID, Severity_Label FROM Dim_Drought"
            )
        }

        crop_map = {
            row["Crop_Name"]: row["Crop_ID"]
            for row in conn.execute(
                "SELECT Crop_ID, Crop_Name FROM Dim_Crop"
            )
        }

        # -----------------------------------------------------
        # LOAD MONTHLY FACT TABLE
        # -----------------------------------------------------

        before_fc = conn.execute(
            "SELECT COUNT(*) FROM Fact_Climate"
        ).fetchone()[0]

        fc_rows = [
            (
                region_map[row["District"]],
                time_map[(int(row["Year"]), int(row["Month"]))],
                season_time_map[(int(row["Year"]), row["Season"])],
                drought_map[row["Drought_Severity_Label"]],
                float(row["Rainfall_mm"]),
                float(row["Temperature_C"]),
                float(row["Temp_Max_C"]),
                float(row["Temp_Min_C"]),
                float(row["Humidity_pct"]),
                float(row["Soil_Moisture_pct"]),
                float(row["Solar_Radiation_MJ_m2_day"]),
                float(row["Diurnal_Temp_Range_C"]),
                float(row["Rainfall_Anomaly_pct"]),
                float(row["Drought_Index"]),
                int(str(row["Is_Synthetic"]).lower() in ("true", "1", "yes")),
            )
            for _, row in climate_valid.iterrows()
        ]

        conn.executemany(
            """
            INSERT INTO Fact_Climate (
                Region_ID, Time_ID, Season_Time_ID, Drought_ID,
                Rainfall_mm, Temperature_C, Temp_Max_C, Temp_Min_C,
                Humidity_pct, Soil_Moisture_pct, Solar_Radiation_MJ_m2_day,
                Diurnal_Temp_Range_C, Rainfall_Anomaly_pct,
                Drought_Index, Is_Synthetic
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(Region_ID, Time_ID) DO UPDATE SET
                Drought_ID = excluded.Drought_ID,
                Rainfall_Anomaly_pct = excluded.Rainfall_Anomaly_pct,
                Drought_Index = excluded.Drought_Index
            """,
            fc_rows,
        )

        after_fc = conn.execute(
            "SELECT COUNT(*) FROM Fact_Climate"
        ).fetchone()[0]

        loaded_fc = after_fc - before_fc

        # -----------------------------------------------------
        # LOAD DAILY FACT TABLE
        # -----------------------------------------------------

        print("[START] Loading daily climate records...")

        before_daily = conn.execute(
            "SELECT COUNT(*) FROM Fact_Daily_Climate"
        ).fetchone()[0]

        daily_rows = []

        for _, row in daily_climate_valid.iterrows():

            is_synthetic = int(
                str(row["Is_Synthetic"]).lower() in ("true", "1", "yes")
            )

            daily_rows.append(
                (
                    region_map[row["District"]],
                    row["Observation_Date"],
                    int(row["Year"]),
                    int(row["Month"]),
                    int(row["Day"]),
                    int(row["DayOfYear"]),
                    row["Season"],
                    float(row["Rainfall_mm"]),
                    float(row["Temperature_C"]),
                    float(row["Temp_Max_C"]),
                    float(row["Temp_Min_C"]),
                    float(row["Humidity_pct"]),
                    float(row["Soil_Moisture_pct"]),
                    float(row["Solar_Radiation_MJ_m2_day"]),
                    float(row["Diurnal_Temp_Range_C"]),
                    float(row["Rainfall_7Day_Sum_mm"]),
                    float(row["Rainfall_30Day_Sum_mm"]),
                    str(row["Data_Source"]),
                    is_synthetic,
                )
            )

        conn.executemany(
            """
            INSERT INTO Fact_Daily_Climate (
                Region_ID,
                Observation_Date,
                Year,
                Month,
                Day,
                DayOfYear,
                Season,
                Rainfall_mm,
                Temperature_C,
                Temp_Max_C,
                Temp_Min_C,
                Humidity_pct,
                Soil_Moisture_pct,
                Solar_Radiation_MJ_m2_day,
                Diurnal_Temp_Range_C,
                Rainfall_7Day_Sum_mm,
                Rainfall_30Day_Sum_mm,
                Data_Source,
                Is_Synthetic
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(Region_ID, Observation_Date) DO UPDATE SET
                Year = excluded.Year,
                Month = excluded.Month,
                Day = excluded.Day,
                DayOfYear = excluded.DayOfYear,
                Season = excluded.Season,
                Rainfall_mm = excluded.Rainfall_mm,
                Temperature_C = excluded.Temperature_C,
                Temp_Max_C = excluded.Temp_Max_C,
                Temp_Min_C = excluded.Temp_Min_C,
                Humidity_pct = excluded.Humidity_pct,
                Soil_Moisture_pct = excluded.Soil_Moisture_pct,
                Solar_Radiation_MJ_m2_day = excluded.Solar_Radiation_MJ_m2_day,
                Diurnal_Temp_Range_C = excluded.Diurnal_Temp_Range_C,
                Rainfall_7Day_Sum_mm = excluded.Rainfall_7Day_Sum_mm,
                Rainfall_30Day_Sum_mm = excluded.Rainfall_30Day_Sum_mm,
                Data_Source = excluded.Data_Source,
                Is_Synthetic = excluded.Is_Synthetic
            """,
            daily_rows,
        )

        after_daily = conn.execute(
            "SELECT COUNT(*) FROM Fact_Daily_Climate"
        ).fetchone()[0]

        loaded_daily = after_daily - before_daily

        print(f"[OK] Daily fact table total: {after_daily}")

        # -----------------------------------------------------
        # LOAD CROP YIELD FACT TABLE
        # -----------------------------------------------------

        before_fy = conn.execute(
            "SELECT COUNT(*) FROM Fact_Crop_Yield"
        ).fetchone()[0]

        fy_rows = [
            (
                region_map[row["District"]],
                season_time_map[(int(row["Year"]), row["Season"])],
                crop_map[row["Crop_Name"]],
                float(row["Cultivated_Area_ha"]),
                float(row["Production_tonnes"]),
                float(row["Crop_Yield_ton_ha"]),
                float(row["Synthetic_NDVI_Proxy"]),
                1,
            )
            for _, row in crop_valid.iterrows()
        ]

        conn.executemany(
            """
            INSERT OR IGNORE INTO Fact_Crop_Yield (
                Region_ID, Season_Time_ID, Crop_ID,
                Cultivated_Area_ha, Production_tonnes,
                Crop_Yield_ton_ha, Synthetic_NDVI_Proxy,
                Is_Synthetic
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            fy_rows,
        )

        after_fy = conn.execute(
            "SELECT COUNT(*) FROM Fact_Crop_Yield"
        ).fetchone()[0]

        loaded_fy = after_fy - before_fy

        # -----------------------------------------------------
        # WAREHOUSE METADATA
        # -----------------------------------------------------

        meta_entries = [
            (
                "Dim_Region",
                "Dimension",
                "Star & Constellation",
                "1 row per Maharashtra district",
                "5 target districts with WGS84 coordinates",
            ),
            (
                "Dim_Time",
                "Dimension",
                "Star (Monthly)",
                "1 row per Year x Month (2015-2025)",
                "132 monthly periods",
            ),
            (
                "Dim_Season_Time",
                "Dimension",
                "Conformed Constellation",
                "1 row per Year x Season",
                "33 seasonal periods",
            ),
            (
                "Dim_Crop",
                "Dimension",
                "Constellation",
                "1 row per Crop",
                "7 major Maharashtra crops",
            ),
            (
                "Dim_Drought",
                "Dimension",
                "Star",
                "1 row per Severity class",
                "Dataset tertile labels (Low/Moderate/High)",
            ),
            (
                "Fact_Climate",
                "Fact",
                "Primary Star & Constellation",
                "District x Year x Month",
                "NASA POWER monthly climate observations",
            ),
            (
                "Fact_Daily_Climate",
                "Fact",
                "Daily Climate Fact",
                "District x Observation Date",
                "NASA POWER daily climate observations",
            ),
            (
                "Fact_Crop_Yield",
                "Fact",
                "Constellation",
                "District x Year x Season x Crop",
                "Separately labelled synthetic agronomic demo",
            ),
            (
                "Dim_Region_SF",
                "Snowflake Dimension",
                "Educational Snowflake Demo",
                "Normalized District -> State -> Country & AgroZone",
                "Demonstrates 3NF dimension normalization",
            ),
            (
                "Mart_Scarcity_Zone_Climate",
                "Data Mart View",
                "Educational Data Mart",
                "Solapur & Ahilyanagar monthly view",
                "Local partitioning demonstration",
            ),
        ]

        conn.executemany(
            """
            INSERT OR REPLACE INTO Warehouse_Metadata
            (Object_Name, Object_Type, Schema_Role, Grain_Desc, Source_Note)
            VALUES (?, ?, ?, ?, ?)
            """,
            meta_entries,
        )

        # -----------------------------------------------------
        # ETL AUDIT LOGS
        # -----------------------------------------------------

        log_entries = [
            (
                ts,
                "FULL_ETL",
                "Fact_Climate",
                len(climate_df),
                len(climate_valid),
                loaded_fc,
                len(rejected_climate),
                "SUCCESS",
                f"Total rows in Fact_Climate: {after_fc}",
            ),
            (
                ts,
                "FULL_ETL",
                "Fact_Daily_Climate",
                len(daily_climate_df),
                len(daily_climate_valid),
                loaded_daily,
                len(rejected_daily),
                "SUCCESS",
                f"Total rows in Fact_Daily_Climate: {after_daily}",
            ),
            (
                ts,
                "FULL_ETL",
                "Fact_Crop_Yield",
                len(crop_df),
                len(crop_valid),
                loaded_fy,
                len(rejected_crop),
                "SUCCESS",
                f"Total rows in Fact_Crop_Yield: {after_fy}",
            ),
        ]

        conn.executemany(
            """
            INSERT INTO ETL_Log (
                Run_Timestamp,
                Pipeline_Stage,
                Target_Table,
                Rows_Extracted,
                Rows_Validated,
                Rows_Loaded,
                Rows_Rejected,
                Status,
                Notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            log_entries,
        )

    # ---------------------------------------------------------
    # 7. VERIFY
    # ---------------------------------------------------------

    summary = wm.get_schema_summary()

    etl_logs = wm.query(
        """
        SELECT *
        FROM ETL_Log
        ORDER BY Log_ID DESC
        LIMIT 10
        """
    )

    table_counts = summary["table_counts"]

    etl_report = {
        "last_run_utc": ts,
        "fact_climate_total": table_counts["Fact_Climate"],
        "fact_daily_climate_total": table_counts["Fact_Daily_Climate"],
        "fact_crop_yield_total": table_counts["Fact_Crop_Yield"],
        "table_counts": table_counts,
        "recent_etl_logs": etl_logs,
    }

    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    with open(
        METADATA_DIR / "etl_log.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(etl_report, file, indent=2)

    # ---------------------------------------------------------
    # 8. FINAL SUMMARY
    # ---------------------------------------------------------

    print("\n[OK] ETL Pipeline completed and verified.")

    print(
        f"Monthly Fact_Climate: {table_counts['Fact_Climate']} "
        f"(new rows: {loaded_fc})"
    )

    print(
        f"Daily Fact_Daily_Climate: {table_counts['Fact_Daily_Climate']} "
        f"(new rows: {loaded_daily})"
    )

    print(
        f"Crop Fact_Crop_Yield: {table_counts['Fact_Crop_Yield']} "
        f"(new rows: {loaded_fy})"
    )

    print("\n[OK] ETL report saved.")

    return etl_report


if __name__ == "__main__":
    run_etl()
