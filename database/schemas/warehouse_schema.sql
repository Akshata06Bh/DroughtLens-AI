-- ============================================================================
-- DroughtLens AI - Relational Data Warehouse Schema (SQLite)
-- Covers Unit 1 (Data Warehousing) & Unit 2 (Dimensional Modelling):
--   1. Primary Star Schema (Dim_Region, Dim_Time, Dim_Crop, Dim_Drought,
--      Dim_Season_Time, Fact_Climate, Fact_Crop_Yield)
--   2. Normalized Snowflake Schema Demonstration
--   3. Fact Constellation (Conformed Dimensions across Climate & Crop Yield)
--   4. Data Mart / Partitioned Views + ETL Audit & Metadata Tables
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- 1. PRIMARY STAR & CONFORMED DIMENSIONS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Region (
    Region_ID     INTEGER PRIMARY KEY AUTOINCREMENT,
    District_Name TEXT    NOT NULL UNIQUE,
    State_Name    TEXT    NOT NULL,
    Country       TEXT    NOT NULL DEFAULT 'India',
    Latitude      REAL    NOT NULL,
    Longitude     REAL    NOT NULL,
    Agro_Zone     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS Dim_Time (
    Time_ID          INTEGER PRIMARY KEY AUTOINCREMENT,
    Year             INTEGER NOT NULL,
    Month            INTEGER NOT NULL,
    Quarter          TEXT    NOT NULL,
    Season           TEXT    NOT NULL,
    Observation_Date TEXT    NOT NULL,
    UNIQUE(Year, Month)
);

CREATE TABLE IF NOT EXISTS Dim_Season_Time (
    Season_Time_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Year           INTEGER NOT NULL,
    Season         TEXT    NOT NULL,
    UNIQUE(Year, Season)
);

CREATE TABLE IF NOT EXISTS Dim_Crop (
    Crop_ID        INTEGER PRIMARY KEY AUTOINCREMENT,
    Crop_Name      TEXT    NOT NULL UNIQUE,
    Crop_Category  TEXT    NOT NULL,
    Primary_Season TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS Dim_Drought (
    Drought_ID            INTEGER PRIMARY KEY AUTOINCREMENT,
    Severity_Label        TEXT    NOT NULL UNIQUE,
    Severity_Code         INTEGER NOT NULL UNIQUE,
    Classification_Method TEXT    NOT NULL
);

-- ----------------------------------------------------------------------------
-- 2. FACT TABLES (FACT CONSTELLATION WITH DISTINCT GRANULARITY)
-- ----------------------------------------------------------------------------
-- Grain: District x Year x Month (Real NASA POWER observations)
CREATE TABLE IF NOT EXISTS Fact_Climate (
    Climate_Fact_ID           INTEGER PRIMARY KEY AUTOINCREMENT,
    Region_ID                 INTEGER NOT NULL,
    Time_ID                   INTEGER NOT NULL,
    Season_Time_ID            INTEGER NOT NULL,
    Drought_ID                INTEGER NOT NULL,
    Rainfall_mm               REAL    NOT NULL,
    Temperature_C             REAL    NOT NULL,
    Temp_Max_C                REAL    NOT NULL,
    Temp_Min_C                REAL    NOT NULL,
    Humidity_pct              REAL    NOT NULL,
    Soil_Moisture_pct         REAL    NOT NULL,
    Solar_Radiation_MJ_m2_day REAL    NOT NULL,
    Diurnal_Temp_Range_C      REAL    NOT NULL,
    Rainfall_Anomaly_pct      REAL    NOT NULL,
    Drought_Index             REAL    NOT NULL,
    Is_Synthetic              INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (Region_ID)      REFERENCES Dim_Region(Region_ID),
    FOREIGN KEY (Time_ID)        REFERENCES Dim_Time(Time_ID),
    FOREIGN KEY (Season_Time_ID) REFERENCES Dim_Season_Time(Season_Time_ID),
    FOREIGN KEY (Drought_ID)     REFERENCES Dim_Drought(Drought_ID),
    UNIQUE(Region_ID, Time_ID)
);

-- Grain: District x Year x Season x Crop (Separately labelled synthetic demo)
CREATE TABLE IF NOT EXISTS Fact_Crop_Yield (
    Yield_Fact_ID        INTEGER PRIMARY KEY AUTOINCREMENT,
    Region_ID            INTEGER NOT NULL,
    Season_Time_ID       INTEGER NOT NULL,
    Crop_ID              INTEGER NOT NULL,
    Cultivated_Area_ha   REAL    NOT NULL,
    Production_tonnes    REAL    NOT NULL,
    Crop_Yield_ton_ha    REAL    NOT NULL,
    Synthetic_NDVI_Proxy REAL    NOT NULL,
    Is_Synthetic         INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (Region_ID)      REFERENCES Dim_Region(Region_ID),
    FOREIGN KEY (Season_Time_ID) REFERENCES Dim_Season_Time(Season_Time_ID),
    FOREIGN KEY (Crop_ID)        REFERENCES Dim_Crop(Crop_ID),
    UNIQUE(Region_ID, Season_Time_ID, Crop_ID)
);

-- ----------------------------------------------------------------------------
-- 3. SNOWFLAKE SCHEMA EDUCATIONAL DEMONSTRATION (Normalized Hierarchies)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Country_SF (
    Country_ID   INTEGER PRIMARY KEY AUTOINCREMENT,
    Country_Name TEXT    NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Dim_State_SF (
    State_ID   INTEGER PRIMARY KEY AUTOINCREMENT,
    State_Name TEXT    NOT NULL UNIQUE,
    Country_ID INTEGER NOT NULL,
    FOREIGN KEY (Country_ID) REFERENCES Dim_Country_SF(Country_ID)
);

CREATE TABLE IF NOT EXISTS Dim_AgroZone_SF (
    Agro_Zone_ID   INTEGER PRIMARY KEY AUTOINCREMENT,
    Agro_Zone_Name TEXT    NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Dim_Region_SF (
    Region_SF_ID  INTEGER PRIMARY KEY AUTOINCREMENT,
    District_Name TEXT    NOT NULL UNIQUE,
    State_ID      INTEGER NOT NULL,
    Agro_Zone_ID  INTEGER NOT NULL,
    FOREIGN KEY (State_ID)     REFERENCES Dim_State_SF(State_ID),
    FOREIGN KEY (Agro_Zone_ID) REFERENCES Dim_AgroZone_SF(Agro_Zone_ID)
);

CREATE TABLE IF NOT EXISTS Dim_Year_SF (
    Year_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Year    INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Dim_Quarter_SF (
    Quarter_ID   INTEGER PRIMARY KEY AUTOINCREMENT,
    Quarter_Name TEXT    NOT NULL,
    Year_ID      INTEGER NOT NULL,
    FOREIGN KEY (Year_ID) REFERENCES Dim_Year_SF(Year_ID),
    UNIQUE(Quarter_Name, Year_ID)
);

CREATE TABLE IF NOT EXISTS Dim_Month_SF (
    Month_SF_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Month       INTEGER NOT NULL,
    Season      TEXT    NOT NULL,
    Quarter_ID  INTEGER NOT NULL,
    FOREIGN KEY (Quarter_ID) REFERENCES Dim_Quarter_SF(Quarter_ID),
    UNIQUE(Month, Quarter_ID)
);

-- ----------------------------------------------------------------------------
-- 4. EDUCATIONAL DATA MART / PARTITIONED SIMULATION VIEWS
-- ----------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS Mart_Scarcity_Zone_Climate AS
SELECT r.District_Name, t.Year, t.Month, t.Season, d.Severity_Label,
       f.Rainfall_mm, f.Temperature_C, f.Humidity_pct, f.Soil_Moisture_pct, f.Drought_Index
FROM Fact_Climate f
JOIN Dim_Region r ON f.Region_ID = r.Region_ID
JOIN Dim_Time t ON f.Time_ID = t.Time_ID
JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID
WHERE r.District_Name IN ('Solapur', 'Ahilyanagar');

CREATE VIEW IF NOT EXISTS Mart_Western_Transition_Climate AS
SELECT r.District_Name, t.Year, t.Month, t.Season, d.Severity_Label,
       f.Rainfall_mm, f.Temperature_C, f.Humidity_pct, f.Soil_Moisture_pct, f.Drought_Index
FROM Fact_Climate f
JOIN Dim_Region r ON f.Region_ID = r.Region_ID
JOIN Dim_Time t ON f.Time_ID = t.Time_ID
JOIN Dim_Drought d ON f.Drought_ID = d.Drought_ID
WHERE r.District_Name IN ('Pune', 'Nashik', 'Satara');

-- ----------------------------------------------------------------------------
-- 5. METADATA, ETL AUDIT LOG & REJECTED ROWS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ETL_Log (
    Log_ID           INTEGER PRIMARY KEY AUTOINCREMENT,
    Run_Timestamp    TEXT    NOT NULL,
    Pipeline_Stage   TEXT    NOT NULL,
    Target_Table     TEXT    NOT NULL,
    Rows_Extracted   INTEGER NOT NULL,
    Rows_Validated   INTEGER NOT NULL,
    Rows_Loaded      INTEGER NOT NULL,
    Rows_Rejected    INTEGER NOT NULL,
    Status           TEXT    NOT NULL,
    Notes            TEXT
);

CREATE TABLE IF NOT EXISTS ETL_Rejected_Rows (
    Reject_ID      INTEGER PRIMARY KEY AUTOINCREMENT,
    Run_Timestamp  TEXT NOT NULL,
    Source_Dataset TEXT NOT NULL,
    Reason         TEXT NOT NULL,
    Raw_Payload    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Warehouse_Metadata (
    Meta_ID     INTEGER PRIMARY KEY AUTOINCREMENT,
    Object_Name TEXT    NOT NULL UNIQUE,
    Object_Type TEXT    NOT NULL,
    Schema_Role TEXT    NOT NULL,
    Grain_Desc  TEXT    NOT NULL,
    Source_Note TEXT    NOT NULL
);

-- ----------------------------------------------------------------------------
-- 6. DAILY CLIMATE FACT TABLE
-- Grain: District x Observation Date
-- Source: NASA POWER daily observations
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Fact_Daily_Climate (
    Daily_Climate_Fact_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Region_ID INTEGER NOT NULL,
    Observation_Date TEXT NOT NULL,
    Year INTEGER NOT NULL,
    Month INTEGER NOT NULL,
    Day INTEGER NOT NULL,
    DayOfYear INTEGER NOT NULL,
    Season TEXT NOT NULL,
    Rainfall_mm REAL NOT NULL,
    Temperature_C REAL NOT NULL,
    Temp_Max_C REAL NOT NULL,
    Temp_Min_C REAL NOT NULL,
    Humidity_pct REAL NOT NULL,
    Soil_Moisture_pct REAL NOT NULL,
    Solar_Radiation_MJ_m2_day REAL NOT NULL,
    Diurnal_Temp_Range_C REAL NOT NULL,
    Rainfall_7Day_Sum_mm REAL NOT NULL,
    Rainfall_30Day_Sum_mm REAL NOT NULL,
    Data_Source TEXT NOT NULL,
    Is_Synthetic INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (Region_ID) REFERENCES Dim_Region(Region_ID),
    UNIQUE (Region_ID, Observation_Date)
);
