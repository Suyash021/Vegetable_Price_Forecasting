"""Load and clean the data (same steps as the notebook)."""
import pandas as pd

from backend.config import DATA_DIR, VEGETABLES
from backend.logger import logger

PRICE_COLS = ["Min Price", "Max Price", "Modal Price"]


def list_files() -> list:
    return sorted(DATA_DIR.glob("*.xlsx"))


def load_data() -> pd.DataFrame:
    files = list_files()
    if not files:
        raise FileNotFoundError(f"No .xlsx files found in {DATA_DIR}")
    logger.info("Reading %d Excel files", len(files))
    return pd.concat([pd.read_excel(f, header=1) for f in files], ignore_index=True)


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Text: extra spaces, capitalisation and spelling
    text_cols = ["State/UT", "District", "Market", "Commodity", "Variety", "Grade", "Price Unit"]
    df[text_cols] = df[text_cols].apply(lambda s: s.astype(str).str.strip())
    df["Commodity"] = df["Commodity"].str.title().replace(
        {"Onions": "Onion", "Potatoes": "Potato", "Tomatoes": "Tomato"})
    df["Grade"] = df["Grade"].str.lower().replace({"faq": "FAQ", "local": "Local"})
    df["Market"] = (df["Market"].str.replace("A.P.M.C.", "APMC", regex=False)
                                .str.replace("Nasik", "Nashik", regex=False))

    # Dates (three formats appear in the files)
    dates = pd.to_datetime(df["Price Date"], format="%d-%m-%Y", errors="coerce")
    for fmt in ["%Y-%m-%d", "%d/%m/%Y"]:
        dates = dates.fillna(pd.to_datetime(df["Price Date"], format=fmt, errors="coerce"))
    df["Price Date"] = dates

    # Prices: text to number
    for col in PRICE_COLS:
        text = df[col].astype(str).str.replace(r"Rs|,", "", regex=True).str.strip()
        df[col] = pd.to_numeric(text, errors="coerce").astype(float)

    # Rs./Kg to Rs./Quintal
    kg = df["Price Unit"] == "Rs./Kg"
    df.loc[kg, PRICE_COLS] *= 100
    df.loc[kg, "Price Unit"] = "Rs./Quintal"

    # Min and Max in the right order
    swap = df["Min Price"] > df["Max Price"]
    df.loc[swap, ["Min Price", "Max Price"]] = df.loc[swap, ["Max Price", "Min Price"]].values

    # Remove missing, implausible and repeated rows
    df = df.dropna(subset=PRICE_COLS)
    usual = df.groupby(["Commodity", "Market"])["Modal Price"].transform("median")
    ratio = df["Modal Price"] / usual
    df = df[ratio.between(0.2, 5) & (df["Max Price"] <= 5 * df["Modal Price"])]
    df = df.drop_duplicates()

    logger.info("Clean rows: %d", len(df))
    return df


def weekly_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Median price of all markets for each week."""
    weekly = pd.DataFrame()
    for veg in VEGETABLES:
        prices = df[df["Commodity"] == veg].set_index("Price Date")["Modal Price"]
        if prices.empty:
            raise ValueError(f"No data found for {veg}")
        weekly[veg] = prices.resample("W-SUN").median()
    # drop the last (incomplete) week, fill gaps
    return weekly.iloc[:-1].interpolate()
