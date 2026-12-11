"""All the settings of the project in one place."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
LOG_FILE = BASE_DIR / "logs" / "app.log"

VEGETABLES = ["Onion", "Potato", "Tomato"]
WEEKS = 14  # about 3 months
