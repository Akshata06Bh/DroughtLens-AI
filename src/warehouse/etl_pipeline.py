"""
Phase 3: Reproducible & Idempotent ETL Pipeline (Extract -> Validate -> Transform -> Load -> Verify).
Populates Star Schema, Snowflake Schema demonstration, Fact Constellation,
Data Marts, Metadata, and ETL_Log in SQLite without duplicating rows across re-runs.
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
    """Execute full Extract -> Validate -> Transform -> Load -> Verify ETL pipeline."""
    ts = datetime.now(timezone.utc).isoformat()
    wm = WarehouseManager()
    wm.initialize_schema()

    # 1. EXTRACT
    climate_df = pd.read_csv(CLIMATE_PROCESSED_FILE)
    crop_df = pd.read_csv(CROP_YIELD_PROCESSED_FILE)

    # 2. VALIDATE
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

    valid_crop_mask = (
        crop_df["District"].isin(DISTRICT_COORDS.keys())
        & (crop_df["Crop_Yield_ton_ha"] > 0)
        & (crop_df["Cultivated_Area_ha"] > 0)
    )
    rejected_crop = crop_df[~valid_crop_mask]
    crop_valid = crop_df[valid_crop_mask].copy()

    thresholds_file = METADATA_DIR / "thresholds.json"
    thresholds = json.loads(thresholds_file.read_text(encoding="utf-8")) if thresholds_file.exists() else {}
    method_desc = thresholds.get(
        "method",
        "Analytical composite anomaly + moisture aridity index (train-set percentile tertiles)",
    )

    with wm.get_connection() as conn:
        # Log rejected rows if any
        for _, r in rejected_climate.iterrows():
            conn.execute(
                "INSERT INTO ETL_Rejected_Rows (Run_Timestamp, Source_Dataset, Reason, Raw_Payload) VALUES (?, ?, ?, ?)",
                (ts, "climate_monthly_processed", "Failed range/domain validation", r.to_json()),
            )
        for _, r in rejected_crop.iterrows():
            conn.execute(
                "INSERT INTO ETL_Rejected_Rows (Run_Timestamp, Source_Dataset, Reason, Raw_Payload) VALUES (?, ?, ?, ?)",
                (ts, "crop_yield_seasonal_processed", "Failed range/domain validation", r.to_json()),
            )

        # 3 & 4. TRANSFORM & LOAD DIMENSIONS (Idempotent INSERT OR IGNORE)
        for district, info in DISTRICT_COORDS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Region (District_Name, State_Name, Country, Latitude, Longitude, Agro_Zone)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (district, STATE, COUNTRY, info["lat"], info["lon"], info["agro_zone"]),
            )

        for _, row in climate_valid[["Year", "Month", "Quarter", "Season", "Observation_Date"]].drop_duplicates().iterrows():
            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Time (Year, Month, Quarter, Season, Observation_Date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (int(row["Year"]), int(row["Month"]), row["Quarter"], row["Season"], row["Observation_Date"]),
            )

        for _, row in climate_valid[["Year", "Season"]].drop_duplicates().iterrows():
            conn.execute(
                "INSERT OR IGNORE INTO Dim_Season_Time (Year, Season) VALUES (?, ?)",
                (int(row["Year"]), row["Season"]),
            )

        for season, crops in CROP_CATALOG.items():
            for entry in crops:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO Dim_Crop (Crop_Name, Crop_Category, Primary_Season)
                    VALUES (?, ?, ?)
                    """,
                    (entry["crop"], entry["category"], season),
                )

        for code, label in DROUGHT_SEVERITY_LABELS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO Dim_Drought (Severity_Label, Severity_Code, Classification_Method)
                VALUES (?, ?, ?)
                """,
                (label, int(code), method_desc),
            )

        # Populate Snowflake educational dimension tables
        conn.execute("INSERT OR IGNORE INTO Dim_Country_SF (Country_Name) VALUES (?)", (COUNTRY,))
        country_id = conn.execute("SELECT Country_ID FROM Dim_Country_SF WHERE Country_Name = ?", (COUNTRY,)).fetchone()[0]
        conn.execute("INSERT OR IGNORE INTO Dim_State_SF (State_Name, Country_ID) VALUES (?, ?)", (STATE, country_id))
        state_id = conn.execute("SELECT State_ID FROM Dim_State_SF WHERE State_Name = ?", (STATE,)).fetchone()[0]

        for district, info in DISTRICT_COORDS.items():
            conn.execute("INSERT OR IGNORE INTO Dim_AgroZone_SF (Agro_Zone_Name) VALUES (?)", (info["agro_zone"],))
            az_id = conn.execute("SELECT Agro_Zone_ID FROM Dim_AgroZone_SF WHERE Agro_Zone_Name = ?", (info["agro_zone"],)).fetchone()[0]
            conn.execute(
                "INSERT OR IGNORE INTO Dim_Region_SF (District_Name, State_ID, Agro_Zone_ID) VALUES (?, ?, ?)",
                (district, state_id, az_id),
            )

        for _, row in climate_valid[["Year", "Quarter", "Month", "Season"]].drop_duplicates().iterrows():
            conn.execute("INSERT OR IGNORE INTO Dim_Year_SF (Year) VALUES (?)", (int(row["Year"]),))
            y_id = conn.execute("SELECT Year_ID FROM Dim_Year_SF WHERE Year = ?", (int(row["Year"]),)).fetchone()[0]
            conn.execute("INSERT OR IGNORE INTO Dim_Quarter_SF (Quarter_Name, Year_ID) VALUES (?, ?)", (row["Quarter"], y_id))
            q_id = conn.execute("SELECT Quarter_ID FROM Dim_Quarter_SF WHERE Quarter_Name = ? AND Year_ID = ?", (row["Quarter"], y_id)).fetchone()[0]
            conn.execute("INSERT OR IGNORE INTO Dim_Month_SF (Month, Season, Quarter_ID) VALUES (?, ?, ?)", (int(row["Month"]), row["Season"], q_id))

        # Lookup maps for foreign keys
        region_map = {r["District_Name"]: r["Region_ID"] for r in conn.execute("SELECT Region_ID, District_Name FROM Dim_Region")}
        time_map = {(r["Year"], r["Month"]): r["Time_ID"] for r in conn.execute("SELECT Time_ID, Year, Month FROM Dim_Time")}
        season_time_map = {(r["Year"], r["Season"]): r["Season_Time_ID"] for r in conn.execute("SELECT Season_Time_ID, Year, Season FROM Dim_Season_Time")}
        drought_map = {r["Severity_Label"]: r["Drought_ID"] for r in conn.execute("SELECT Drought_ID, Severity_Label FROM Dim_Drought")}
        crop_map = {r["Crop_Name"]: r["Crop_ID"] for r in conn.execute("SELECT Crop_ID, Crop_Name FROM Dim_Crop")}

        # LOAD Fact_Climate (Idempotent via UNIQUE(Region_ID, Time_ID))
        before_fc = conn.execute("SELECT COUNT(*) FROM Fact_Climate").fetchone()[0]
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
                1 if bool(row["Is_Synthetic"]) else 0,
            )
            for _, row in climate_valid.iterrows()
        ]
        conn.executemany(
            """
            INSERT INTO Fact_Climate (
                Region_ID, Time_ID, Season_Time_ID, Drought_ID,
                Rainfall_mm, Temperature_C, Temp_Max_C, Temp_Min_C,
                Humidity_pct, Soil_Moisture_pct, Solar_Radiation_MJ_m2_day,
                Diurnal_Temp_Range_C, Rainfall_Anomaly_pct, Drought_Index, Is_Synthetic
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(Region_ID, Time_ID) DO UPDATE SET
                Drought_ID = excluded.Drought_ID,
                Rainfall_Anomaly_pct = excluded.Rainfall_Anomaly_pct,
                Drought_Index = excluded.Drought_Index
            """,
            fc_rows,
        )
        after_fc = conn.execute("SELECT COUNT(*) FROM Fact_Climate").fetchone()[0]
        loaded_fc = after_fc - before_fc

        # LOAD Fact_Crop_Yield (Idempotent via UNIQUE(Region_ID, Season_Time_ID, Crop_ID))
        before_fy = conn.execute("SELECT COUNT(*) FROM Fact_Crop_Yield").fetchone()[0]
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
                Cultivated_Area_ha, Production_tonnes, Crop_Yield_ton_ha,
                Synthetic_NDVI_Proxy, Is_Synthetic
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            fy_rows,
        )
        after_fy = conn.execute("SELECT COUNT(*) FROM Fact_Crop_Yield").fetchone()[0]
        loaded_fy = after_fy - before_fy

        # Populate Warehouse_Metadata
        meta_entries = [
            ("Dim_Region", "Dimension", "Star & Constellation", "1 row per Maharashtra district", "5 target districts with WGS84 coords"),
            ("Dim_Time", "Dimension", "Star (Monthly)", "1 row per Year x Month (2015-2025)", "132 monthly periods"),
            ("Dim_Season_Time", "Dimension", "Conformed Constellation", "1 row per Year x Season", "33 seasonal periods"),
            ("Dim_Crop", "Dimension", "Constellation", "1 row per Crop", "7 major Maharashtra crops"),
            ("Dim_Drought", "Dimension", "Star", "1 row per Severity class", "Dataset tertile labels (Low/Moderate/High)"),
            ("Fact_Climate", "Fact", "Primary Star & Constellation", "District x Year x Month", "Real NASA POWER AG monthly observations"),
            ("Fact_Crop_Yield", "Fact", "Constellation", "District x Year x Season x Crop", "Separately labelled synthetic agronomic demo"),
            ("Dim_Region_SF", "Snowflake Dimension", "Educational Snowflake Demo", "Normalized District -> State -> Country & AgroZone", "Demonstrates 3NF dimension normalization"),
            ("Mart_Scarcity_Zone_Climate", "Data Mart View", "Educational Distributed/Mart Demo", "Solapur & Ahilyanagar monthly view", "Local partitioning demonstration"),
        ]
        conn.executemany(
            """
            INSERT OR REPLACE INTO Warehouse_Metadata (Object_Name, Object_Type, Schema_Role, Grain_Desc, Source_Note)
            VALUES (?, ?, ?, ?, ?)
            """,
            meta_entries,
        )

        # Record ETL_Log
        conn.execute(
            """
            INSERT INTO ETL_Log (Run_Timestamp, Pipeline_Stage, Target_Table, Rows_Extracted, Rows_Validated, Rows_Loaded, Rows_Rejected, Status, Notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, "FULL_ETL", "Fact_Climate", len(climate_df), len(climate_valid), loaded_fc, len(rejected_climate), "SUCCESS", f"Total rows in Fact_Climate: {after_fc}"),
        )
        conn.execute(
            """
            INSERT INTO ETL_Log (Run_Timestamp, Pipeline_Stage, Target_Table, Rows_Extracted, Rows_Validated, Rows_Loaded, Rows_Rejected, Status, Notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, "FULL_ETL", "Fact_Crop_Yield", len(crop_df), len(crop_valid), loaded_fy, len(rejected_crop), "SUCCESS", f"Total rows in Fact_Crop_Yield: {after_fy}"),
        )

    # 5. VERIFY
    summary = wm.get_schema_summary()
    etl_logs = wm.query("SELECT * FROM ETL_Log ORDER BY Log_ID DESC LIMIT 10")
    etl_report = {
        "last_run_utc": ts,
        "fact_climate_total": summary["table_counts"]["Fact_Climate"],
        "fact_crop_yield_total": summary["table_counts"]["Fact_Crop_Yield"],
        "table_counts": summary["table_counts"],
        "recent_etl_logs": etl_logs,
    }
    with open(METADATA_DIR / "etl_log.json", "w", encoding="utf-8") as f:
        json.dump(etl_report, f, indent=2)

    print("[OK] ETL Pipeline completed & verified.")
    print(f"     Fact_Climate rows: {summary['table_counts']['Fact_Climate']} (new loaded: {loaded_fc})")
    print(f"     Fact_Crop_Yield rows: {summary['table_counts']['Fact_Crop_Yield']} (new loaded: {loaded_fy})")
    return etl_report


if __name__ == "__main__":
    run_etl()
