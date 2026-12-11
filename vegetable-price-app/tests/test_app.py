"""Run:  python -m pytest"""
import numpy as np
import pandas as pd
import pytest

from backend.data import clean_data
from backend.model import forecast_vegetable
from backend.schemas import ForecastResponse


def fake_series(weeks=150):
    dates = pd.date_range("2024-01-07", periods=weeks, freq="W-SUN")
    prices = 1500 + 400 * np.sin(np.arange(weeks) * 2 * np.pi / 52)
    return pd.Series(prices, index=dates)


def test_cleaning_converts_kg_to_quintal():
    row = {"State/UT": "Maharashtra", "District": "Pune", "Market": "A.P.M.C. Nasik ",
           "Commodity": "onions", "Variety": "Other", "Grade": "faq",
           "Min Price": "10", "Max Price": 20.0, "Modal Price": "15",
           "Price Unit": "Rs./Kg", "Price Date": "01-01-2024"}
    clean = clean_data(pd.DataFrame([row])).iloc[0]
    assert clean["Commodity"] == "Onion"
    assert clean["Market"] == "APMC Nashik"
    assert clean["Modal Price"] == 1500


def test_forecast_matches_schema():
    result = ForecastResponse(**forecast_vegetable(fake_series(), "Onion"))
    assert len(result.forecast) == 14
    assert len(result.monthly) == 3


def test_too_little_data():
    with pytest.raises(ValueError):
        forecast_vegetable(fake_series(50), "Onion")


def test_api():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/forecast/Carrot").status_code == 422  # rejected by validation
