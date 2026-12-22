"""
Phase 3 & 4: Warehouse Connection & Metadata Manager for DroughtLens AI.
Provides safe parameterized SQLite access, schema initialization, metadata
inspection, and educational schema query demonstrations (Star, Snowflake,
Fact Constellation, and Data Marts).
"""

import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config.settings import SCHEMAS_DIR, WAREHOUSE_DB

SCHEMA_SQL_FILE = SCHEMAS_DIR / "warehouse_schema.sql"


class WarehouseManager:
    """Manages SQLite data warehouse connections, DDL execution, and queries."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else WAREHOUSE_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize_schema(self) -> None:
        if not SCHEMA_SQL_FILE.exists():
            raise FileNotFoundError(f"Schema SQL not found at {SCHEMA_SQL_FILE}")
        sql_script = SCHEMA_SQL_FILE.read_text(encoding="utf-8")
        with self.get_connection() as conn:
            conn.executescript(sql_script)

    def query(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    def get_table_counts(self) -> Dict[str, int]:
        tables = [
		"Fact_Daily_Climate",
		"Fact_Climate",
            "Dim_Region",
            "Dim_Time",
            "Dim_Season_Time",
            "Dim_Crop",
            "Dim_Drought",
            "Fact_Climate",
            "Fact_Crop_Yield",
            "Dim_Country_SF",
            "Dim_State_SF",
            "Dim_AgroZone_SF",
            "Dim_Region_SF",
            "Dim_Year_SF",
            "Dim_Quarter_SF",
            "Dim_Month_SF",
            "ETL_Log",
            "ETL_Rejected_Rows",
            "Warehouse_Metadata",
        ]
        counts: Dict[str, int] = {}
        with self.get_connection() as conn:
            for t in tables:
                row = conn.execute(f"SELECT COUNT(*) AS cnt FROM {t}").fetchone()
                counts[t] = int(row["cnt"])
        return counts

    def get_schema_summary(self) -> dict:
        """Return structured schema inventory and educational comparison."""
        counts = self.get_table_counts()
        meta = self.query("SELECT * FROM Warehouse_Metadata ORDER BY Meta_ID")

        # Execute live sample queries for Star, Snowflake, and Fact Constellation
        star_sample = self.query(
            """
            SELECT r.District_Name, t.Season,
                   ROUND(AVG(f.Rainfall_mm), 2) AS Avg_Rainfall_mm,
                   ROUND(AVG(f.Drought_Index), 3) AS Avg_Drought_Index,
                   COUNT(*) AS Months_Count
            FROM Fact_Climate f
            JOIN Dim_Region r ON f.Region_ID = r.Region_ID
            JOIN Dim_Time t ON f.Time_ID = t.Time_ID
            GROUP BY r.District_Name, t.Season
            ORDER BY r.District_Name, t.Season
            LIMIT 6
            """
        )

        snowflake_sample = self.query(
            """
            SELECT c.Country_Name, s.State_Name, az.Agro_Zone_Name, r.District_Name
            FROM Dim_Region_SF r
            JOIN Dim_State_SF s ON r.State_ID = s.State_ID
            JOIN Dim_Country_SF c ON s.Country_ID = c.Country_ID
            JOIN Dim_AgroZone_SF az ON r.Agro_Zone_ID = az.Agro_Zone_ID
            ORDER BY r.District_Name
            """
        )

        constellation_sample = self.query(
            """
            SELECT r.District_Name, st.Year, st.Season,
                   ROUND(AVG(fc.Rainfall_mm), 2) AS Mean_Monthly_Rainfall_mm,
                   ROUND(AVG(fy.Crop_Yield_ton_ha), 3) AS Mean_Crop_Yield_ton_ha,
                   COUNT(DISTINCT fy.Crop_ID) AS Crops_Count
            FROM Fact_Crop_Yield fy
            JOIN Dim_Region r ON fy.Region_ID = r.Region_ID
            JOIN Dim_Season_Time st ON fy.Season_Time_ID = st.Season_Time_ID
            JOIN Fact_Climate fc ON fc.Region_ID = fy.Region_ID AND fc.Season_Time_ID = fy.Season_Time_ID
            GROUP BY r.District_Name, st.Year, st.Season
            ORDER BY st.Year DESC, r.District_Name
            LIMIT 6
            """
        )

        return {
            "database_path": str(self.db_path),
            "table_counts": counts,
            "metadata": meta,
            "sample_outputs": {
                "star_schema": star_sample,
                "snowflake_schema": snowflake_sample,
                "fact_constellation": constellation_sample,
            },
        }
