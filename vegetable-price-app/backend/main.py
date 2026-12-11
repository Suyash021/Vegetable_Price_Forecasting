"""FastAPI backend. Run:  uvicorn backend.main:app --reload"""
from functools import lru_cache

from fastapi import FastAPI, HTTPException

from backend.data import clean_data, list_files, load_data, weekly_prices
from backend.logger import logger
from backend.model import forecast_vegetable
from backend.schemas import ForecastResponse, HealthResponse, Vegetable

app = FastAPI(title="Vegetable Price Forecasting API")


# lru_cache keeps the result in memory, so the slow work happens only once
@lru_cache
def get_weekly():
    return weekly_prices(clean_data(load_data()))


@lru_cache
def get_forecast(vegetable: str):
    return forecast_vegetable(get_weekly()[vegetable], vegetable)


@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok", "excel_files": len(list_files())}


@app.get("/forecast/{vegetable}", response_model=ForecastResponse)
def forecast(vegetable: Vegetable):
    logger.info("Forecast requested: %s", vegetable.value)
    try:
        return get_forecast(vegetable.value)
    except (FileNotFoundError, ValueError) as error:
        logger.error("%s", error)
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Unexpected error")
        raise HTTPException(status_code=500, detail="Server error. Check logs/app.log")


@app.post("/reload")
def reload_data():
    """Call this after adding new Excel files."""
    get_weekly.cache_clear()
    get_forecast.cache_clear()
    logger.info("Cache cleared")
    return {"message": "Data will be reloaded on the next request"}
