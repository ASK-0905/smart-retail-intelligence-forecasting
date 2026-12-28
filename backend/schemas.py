"""Pydantic request and response schemas for the FastAPI backend."""

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    store_nbr: int = Field(..., ge=1, description="Store number")
    onpromotion: int = Field(0, ge=0, description="Number of promoted items")
    day: int = Field(15, ge=1, le=31)
    week: int = Field(25, ge=1, le=53)
    month: int = Field(6, ge=1, le=12)
    year: int = Field(2017, ge=2013, le=2035)
    day_of_week: int = Field(2, ge=0, le=6)
    is_weekend: int = Field(0, ge=0, le=1)
    is_holiday: int = Field(0, ge=0, le=1)
    sales_lag_7: float = Field(0.0, ge=0.0)
    sales_lag_14: float = Field(0.0, ge=0.0)
    sales_lag_30: float = Field(0.0, ge=0.0)
    sales_rolling_mean_7: float = Field(0.0, ge=0.0)
    sales_rolling_mean_30: float = Field(0.0, ge=0.0)


class PredictResponse(BaseModel):
    predicted_sales: float
    model_used: str
