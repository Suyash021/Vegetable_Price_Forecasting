"""Streamlit front end. Run:  streamlit run frontend/app.py"""
import os

import altair as alt
import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Vegetable Price Forecast", page_icon="🥕", layout="wide")
st.title("🍅🧅🥔 Vegetable Price Forecast")
st.caption("Expected prices for the next 3 months, in Rs. per quintal (100 kg)")

vegetable = st.sidebar.selectbox("Vegetable", ["Onion", "Potato", "Tomato"])

if st.sidebar.button("Reload data"):
    try:
        requests.post(f"{API_URL}/reload", timeout=10).raise_for_status()
        st.sidebar.success("Data will be reloaded")
    except requests.RequestException:
        st.sidebar.error("Could not reach the API")

# Ask the API for the forecast
try:
    with st.spinner("Preparing the forecast. The first time can take a few minutes..."):
        response = requests.get(f"{API_URL}/forecast/{vegetable}", timeout=600)
except requests.RequestException:
    st.error(f"Cannot reach the API at {API_URL}. Is the FastAPI server running?")
    st.stop()

if not response.ok:
    try:
        message = response.json()["detail"]
    except (ValueError, KeyError):
        message = response.text
    st.error(message)
    st.stop()

data = response.json()
best = data["best_model"]

# Summary numbers
col1, col2, col3, col4 = st.columns(4)
col1.metric("Latest weekly price", f"Rs. {data['history'][-1]['price']:,.0f}")
col2.metric("Best model", best["model"])
col3.metric("Typical error", f"{best['mape']:.1f}%")
col4.metric("Better than Naive", f"{data['better_than_naive']:.1f}%")

# Chart: past prices, forecast and error range
history = pd.DataFrame(data["history"]).rename(columns={"price": "value"})
history["type"] = "Actual"
future = pd.DataFrame(data["forecast"])
future_line = future.rename(columns={"forecast": "value"})
future_line["type"] = "Forecast"
lines = pd.concat([history, future_line])

line_chart = alt.Chart(lines).mark_line().encode(
    x=alt.X("date:T", title="Date"),
    y=alt.Y("value:Q", title="Rs. per quintal"),
    color=alt.Color("type:N", title=None),
    tooltip=["date:T", alt.Tooltip("value:Q", format=",.0f"), "type:N"],
)
band = alt.Chart(future).mark_area(opacity=0.2).encode(x="date:T", y="low:Q", y2="high:Q")

st.subheader(f"{vegetable} price")
st.altair_chart(band + line_chart, use_container_width=True)
st.caption(f"Data up to {data['last_data_date']}. The shaded area is the typical error range, "
           "so treat the forecast as rough guidance.")

# Monthly table and download
st.subheader("Monthly forecast")
monthly = pd.DataFrame(data["monthly"]).rename(
    columns={"month": "Month", "price": "Price (Rs./quintal)"})
st.dataframe(monthly, hide_index=True)
st.download_button("Download CSV", monthly.to_csv(index=False),
                   file_name=f"{vegetable.lower()}_forecast.csv", mime="text/csv")

# Model comparison
with st.expander("Compare all models"):
    models = pd.DataFrame(data["all_models"])
    models["settings"] = models["settings"].astype(str)
    st.dataframe(models.round(1), hide_index=True)
