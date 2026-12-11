# Vegetable Price Forecasting

Forecasts Onion, Potato and Tomato prices for the next 3 months.
**Streamlit** (front end) calls **FastAPI** (backend), which cleans the data and runs the models.

## Folders
    backend/config.py    settings
    backend/logger.py    logging (terminal + logs/app.log)
    backend/schemas.py   Pydantic models
    backend/data.py      loading and cleaning
    backend/model.py     features, models, forecast
    backend/main.py      API endpoints
    frontend/app.py      Streamlit page
    tests/test_app.py    tests
    data/                put your .xlsx files here

## Run
1. Copy your Excel files into `data/`.
2. Install (once), from this folder:

       python -m venv .venv
       .venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
       pip install -r requirements.txt

3. Terminal 1:  `uvicorn backend.main:app --reload`
4. Terminal 2 (activate .venv again):  `streamlit run frontend/app.py`

API docs: http://127.0.0.1:8000/docs  |  App: http://localhost:8501

## API
| Method | URL | What it does |
|---|---|---|
| GET | /health | server status and number of Excel files |
| GET | /forecast/{vegetable} | forecast for Onion, Potato or Tomato |
| POST | /reload | forget cached results after adding new files |

The first forecast for each vegetable is slow because all models are tested. After that it is cached.
