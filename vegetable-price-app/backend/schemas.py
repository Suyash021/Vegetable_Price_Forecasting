"""Pydantic models: the shape of every API response."""
from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class Vegetable(str, Enum):
    onion = "Onion"
    potato = "Potato"
    tomato = "Tomato"


class PricePoint(BaseModel):
    date: date
    price: float = Field(ge=0, description="Rs. per quintal")


class ForecastPoint(BaseModel):
    date: date
    forecast: float
    low: float
    high: float


class MonthlyPrice(BaseModel):
    month: str  # example: "2026-12"
    price: float


class ModelResult(BaseModel):
    model: str
    settings: dict
    mae: float
    mape: float


class ForecastResponse(BaseModel):
    vegetable: Vegetable
    best_model: ModelResult
    better_than_naive: float = Field(description="Percent lower error than Naive")
    last_data_date: date
    history: list[PricePoint]
    forecast: list[ForecastPoint]
    monthly: list[MonthlyPrice]
    all_models: list[ModelResult]


class HealthResponse(BaseModel):
    status: str
    excel_files: int
