import os
from pathlib import Path
from dotenv import load_dotenv

SRC_DIR = Path(__file__).resolve().parents[1]
load_dotenv(SRC_DIR / ".env")

BASE_PATH = os.path.join(os.getenv("FLET_APP_STORAGE_DATA", "."), "products.db")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
WEATHER_CITY = os.getenv("WEATHER_CITY", "Formosa")
WEATHER_CITY = os.getenv("WEATHER_CITY", "Formosa")
