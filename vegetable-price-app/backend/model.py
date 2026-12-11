"""Features, models, cross-validation and forecasting (same logic as the notebook)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error

from backend.config import WEEKS
from backend.logger import logger

MIN_WEEKS = 104  # first cross-validation training size (2 years)

SETTINGS = ([("Naive", {})]
            + [("Ridge", {"alpha": a}) for a in [1, 10, 100]]
            + [("Random Forest", {"max_depth": d}) for d in [3, 6]])


def make_features(prices, date) -> dict:
    p = np.array(prices)
    week = date.isocalendar().week
    return {
        "change_1w": p[-1] / p[-2] - 1,
        "change_4w": p[-1] / p[-5] - 1,
        "change_13w": p[-1] / p[-14] - 1,
        "gap_to_avg_13w": p[-1] / p[-13:].mean() - 1,
        "gap_to_avg_52w": p[-1] / p[-52:].mean() - 1,
        "season_sin": np.sin(2 * np.pi * week / 52),
        "season_cos": np.cos(2 * np.pi * week / 52),
    }


def make_table(series: pd.Series):
    X, y = [], []
    for t in range(14, len(series)):
        X.append(make_features(series.values[:t], series.index[t]))
        y.append(series.values[t] / series.values[t - 1] - 1)
    return pd.DataFrame(X), np.array(y)


def fit_and_forecast(name: str, settings: dict, train: pd.Series) -> np.ndarray:
    """Train a model, then predict one week at a time for WEEKS weeks."""
    if name == "Naive":
        return np.repeat(train.values[-1], WEEKS)

    if name == "Ridge":
        model = Ridge(**settings)
    else:
        model = RandomForestRegressor(n_estimators=100, min_samples_leaf=10,
                                      random_state=0, **settings)
    model.fit(*make_table(train))

    prices = list(train.values)
    for i in range(WEEKS):
        date = train.index[-1] + pd.Timedelta(weeks=i + 1)
        change = model.predict(pd.DataFrame([make_features(prices, date)]))[0]
        prices.append(prices[-1] * (1 + change))
    return np.array(prices[-WEEKS:])


def cross_validate(series: pd.Series, name: str, settings: dict) -> dict:
    if len(series) < MIN_WEEKS + WEEKS:
        raise ValueError(f"Need at least {MIN_WEEKS + WEEKS} weeks of data, got {len(series)}")

    actual, predicted = [], []
    for cut in range(MIN_WEEKS, len(series) - WEEKS + 1, 6):
        predicted.append(fit_and_forecast(name, settings, series[:cut]))
        actual.append(series.values[cut:cut + WEEKS])
    actual, predicted = np.concatenate(actual), np.concatenate(predicted)

    return {"model": name,
            "settings": settings,
            "mae": float(mean_absolute_error(actual, predicted)),
            "mape": float(np.mean(np.abs(actual - predicted) / actual) * 100)}


def forecast_vegetable(series: pd.Series, vegetable: str) -> dict:
    """Pick the best model for one vegetable and forecast the next 3 months."""
    logger.info("Testing models for %s", vegetable)
    results = [cross_validate(series, name, settings) for name, settings in SETTINGS]
    results.sort(key=lambda r: r["mae"])
    best = results[0]
    naive = next(r for r in results if r["model"] == "Naive")
    logger.info("%s best model: %s %s (MAE %.0f)",
                vegetable, best["model"], best["settings"], best["mae"])

    prices = fit_and_forecast(best["model"], best["settings"], series)
    dates = pd.date_range(series.index[-1] + pd.Timedelta(weeks=1), periods=WEEKS, freq="W-SUN")
    error = best["mape"] / 100

    # Monthly average of the first 3 months after the data ends
    future = pd.Series(prices, index=dates)
    monthly = future.groupby(future.index.to_period("M")).mean()
    monthly = monthly[monthly.index > series.index[-1].to_period("M")].head(3)

    return {
        "vegetable": vegetable,
        "best_model": best,
        "better_than_naive": 100 * (1 - best["mae"] / naive["mae"]),
        "last_data_date": series.index[-1].date(),
        "history": [{"date": d.date(), "price": float(p)} for d, p in series[-104:].items()],
        "forecast": [{"date": d.date(), "forecast": float(p),
                      "low": float(max(p * (1 - error), 0)), "high": float(p * (1 + error))}
                     for d, p in future.items()],
        "monthly": [{"month": str(m), "price": round(float(p))} for m, p in monthly.items()],
        "all_models": results,
    }
