"""Validated Pydantic v2 request schemas for DroughtLens AI API."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

VALID_DISTRICTS = {"Pune", "Solapur", "Ahilyanagar", "Nashik", "Satara"}
VALID_SEASONS = {"Kharif", "Rabi", "Zaid"}
VALID_CROPS = {"Soybean", "Bajra", "Cotton", "Jowar", "Wheat", "Gram", "Groundnut"}


class OLAPQueryRequest(BaseModel):
    operation: Literal["roll_up", "drill_down", "slice", "dice", "pivot"] = "roll_up"
    dimensions: List[str] = Field(default=["District", "Year"], min_length=1, max_length=4)
    measure: str = "Rainfall_mm"
    agg: Literal["AVG", "SUM", "MIN", "MAX", "COUNT"] = "AVG"
    district: Optional[str] = None
    year_start: Optional[int] = Field(default=None, ge=2015, le=2025)
    year_end: Optional[int] = Field(default=None, ge=2015, le=2025)
    season: Optional[str] = None
    crop: Optional[str] = None
    pivot_col: Optional[str] = None


class StatisticalTestRequest(BaseModel):
    test_type: Literal["two_sample_t", "one_way_anova", "chi_square"] = "two_sample_t"
    metric: Literal["Rainfall_mm", "Temperature_C", "Humidity_pct", "Soil_Moisture_pct", "Drought_Index"] = "Rainfall_mm"
    district_a: str = "Pune"
    district_b: str = "Solapur"
    season: Optional[str] = None

    @field_validator("district_a", "district_b")
    @classmethod
    def check_district(cls, v: str) -> str:
        if v not in VALID_DISTRICTS:
            raise ValueError(f"District must be one of {sorted(VALID_DISTRICTS)}")
        return v


class AssociationRuleRequest(BaseModel):
    min_support: float = Field(default=0.12, ge=0.05, le=0.60)
    min_confidence: float = Field(default=0.55, ge=0.20, le=1.00)
    min_lift: float = Field(default=1.05, ge=0.50, le=5.00)


class DroughtPredictRequest(BaseModel):
    district: str = "Solapur"
    month: int = Field(default=7, ge=1, le=12)
    rainfall_mm: float = Field(default=85.0, ge=0.0, le=1500.0)
    temperature_c: float = Field(default=27.5, ge=5.0, le=48.0)
    temp_max_c: Optional[float] = Field(default=None, ge=5.0, le=52.0)
    temp_min_c: Optional[float] = Field(default=None, ge=-2.0, le=42.0)
    humidity_pct: float = Field(default=68.0, ge=5.0, le=100.0)
    soil_moisture_pct: float = Field(default=60.0, ge=5.0, le=100.0)
    solar_radiation_mj_m2_day: float = Field(default=17.5, ge=2.0, le=35.0)

    @field_validator("district")
    @classmethod
    def check_district(cls, v: str) -> str:
        if v not in VALID_DISTRICTS:
            raise ValueError(f"District must be one of {sorted(VALID_DISTRICTS)}")
        return v


class YieldPredictRequest(BaseModel):
    district: str = "Pune"
    season: str = "Kharif"
    crop_name: str = "Soybean"
    seasonal_rainfall_mm: float = Field(default=620.0, ge=0.0, le=3500.0)
    mean_temperature_c: float = Field(default=25.5, ge=10.0, le=45.0)
    mean_humidity_pct: float = Field(default=74.0, ge=10.0, le=100.0)
    mean_soil_moisture_pct: float = Field(default=72.0, ge=10.0, le=100.0)
    mean_solar_rad_mj: float = Field(default=16.5, ge=4.0, le=35.0)
    synthetic_ndvi_proxy: float = Field(default=0.58, ge=0.05, le=0.95)

    @field_validator("district")
    @classmethod
    def check_dist(cls, v: str) -> str:
        if v not in VALID_DISTRICTS:
            raise ValueError(f"District must be one of {sorted(VALID_DISTRICTS)}")
        return v

    @field_validator("season")
    @classmethod
    def check_season(cls, v: str) -> str:
        if v not in VALID_SEASONS:
            raise ValueError(f"Season must be one of {sorted(VALID_SEASONS)}")
        return v

    @field_validator("crop_name")
    @classmethod
    def check_crop(cls, v: str) -> str:
        if v not in VALID_CROPS:
            raise ValueError(f"Crop must be one of {sorted(VALID_CROPS)}")
        return v


class ExplainPredictionRequest(BaseModel):
    model_type: Literal["drought", "yield"] = "drought"
    drought_input: Optional[DroughtPredictRequest] = None
    yield_input: Optional[YieldPredictRequest] = None


class SimulationRequest(BaseModel):
    district: str = "Solapur"
    month: int = Field(default=7, ge=1, le=12)
    crop_name: str = "Bajra"
    rainfall_mm: float = Field(default=55.0, ge=0.0, le=1500.0)
    temperature_c: float = Field(default=29.5, ge=8.0, le=48.0)
    humidity_pct: float = Field(default=58.0, ge=5.0, le=100.0)
    soil_moisture_pct: float = Field(default=52.0, ge=5.0, le=100.0)
    solar_radiation: float = Field(default=18.5, ge=2.0, le=35.0)
    ndvi_proxy: float = Field(default=0.48, ge=0.05, le=0.95)

    @field_validator("district")
    @classmethod
    def check_dist(cls, v: str) -> str:
        if v not in VALID_DISTRICTS:
            raise ValueError(f"District must be one of {sorted(VALID_DISTRICTS)}")
        return v

    @field_validator("crop_name")
    @classmethod
    def check_crop(cls, v: str) -> str:
        if v not in VALID_CROPS:
            raise ValueError(f"Crop must be one of {sorted(VALID_CROPS)}")
        return v
