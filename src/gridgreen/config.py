"""Settings and definitions shared by the notebook, dashboard and tests."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "gridgreen.duckdb"
DEMO_DB_PATH = DATA_DIR / "demo" / "gridgreen_demo.duckdb"
PARQUET_DIR = DATA_DIR / "parquet"
CSV_DIR = DATA_DIR / "csv"
WEATHER_CSV = CSV_DIR / "weather_daily.csv"

# load .env; real environment variables win
load_dotenv(PROJECT_ROOT / ".env")

API_BASE_URL = "https://api.carbonintensity.org.uk"
LOCAL_TZ = ZoneInfo("Europe/London")
SLOT_MINUTES = 30

# the intensity endpoint allows 14 days per request; generation has no stated limit, so use the same
MAX_CHUNK_DAYS = 14

# allowed range from the project brief (gCO2/kWh)
INTENSITY_MIN = 0
INTENSITY_MAX = 1000

# shares are percentages and rounded, so allow 1 point either side of 100
SHARE_TOLERANCE_PP = 1.0

KNOWN_FUELS: tuple[str, ...] = (
    "biomass",
    "coal",
    "gas",
    "hydro",
    "imports",
    "nuclear",
    "other",
    "solar",
    "wind",
)
FUEL_ALIASES: dict[str, str] = {
    "pumped storage": "storage",
    "pumped_storage": "storage",
    "ccgt": "gas",
    "ocgt": "gas",
    "interconnectors": "imports",
}

# fuel groups, explained in the README
ZERO_CARBON_FUELS: tuple[str, ...] = ("hydro", "nuclear", "solar", "wind")
FOSSIL_FUELS: tuple[str, ...] = ("coal", "gas", "oil")
# these always emit CO2
CARBON_EMITTING_FUELS: tuple[str, ...] = (*FOSSIL_FUELS, "biomass")
# biomass emits least of these (about 120 gCO2/kWh), so even 1% of it adds more than 1 g
# and the reading cannot be 0
EMITTING_SHARE_MIN_PP = 1.0
# biomass, imports and other are in neither group: biomass emits, and we do not know
# how imported power was made

# Met Office seasons
SEASON_BY_MONTH: dict[int, str] = {
    12: "Winter",
    1: "Winter",
    2: "Winter",
    3: "Spring",
    4: "Spring",
    5: "Spring",
    6: "Summer",
    7: "Summer",
    8: "Summer",
    9: "Autumn",
    10: "Autumn",
    11: "Autumn",
}
SEASON_ORDER: tuple[str, ...] = ("Winter", "Spring", "Summer", "Autumn")

DATA_SOURCE_LIVE = "neso_api"
DATA_SOURCE_DEMO = "synthetic_demo"

ATTRIBUTION = (
    "Data: NESO Carbon Intensity API (carbonintensity.org.uk), "
    "licensed under CC BY 4.0. 'Actual' values are NESO estimates, "
    "not direct meter readings."
)
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
API_DOCS_URL = "https://carbon-intensity.github.io/api-definitions/"


@dataclass(frozen=True)
class Settings:
    db_path: Path
    api_base_url: str
    timeout_s: float
    max_retries: int
    backoff_base_s: float


def get_settings() -> Settings:
    """Read the settings from the environment, with defaults."""
    return Settings(
        db_path=Path(os.getenv("GRIDGREEN_DB_PATH", str(DEFAULT_DB_PATH))),
        api_base_url=os.getenv("GRIDGREEN_API_BASE_URL", API_BASE_URL),
        timeout_s=float(os.getenv("GRIDGREEN_TIMEOUT_S", "30")),
        max_retries=int(os.getenv("GRIDGREEN_MAX_RETRIES", "4")),
        backoff_base_s=float(os.getenv("GRIDGREEN_BACKOFF_BASE_S", "1.0")),
    )


def get_weather_api_key() -> str:
    """Weather API key from .env. Stops with instructions if it is missing."""
    key = os.getenv("WEATHER_API_KEY", "").strip()
    if not key or key == "your_key_here":
        raise RuntimeError(
            "WEATHER_API_KEY is missing. Copy .env.example to .env and put your own key in it."
        )
    return key


def standardize_fuel(name: str) -> str:
    """Fuel name in lower case, with aliases fixed."""
    key = " ".join(name.strip().lower().split())
    return FUEL_ALIASES.get(key, key)


def fuel_category(fuel: str) -> str:
    """Which group a fuel belongs to."""
    if fuel in ZERO_CARBON_FUELS:
        return "zero_carbon"
    if fuel in FOSSIL_FUELS:
        return "fossil"
    if fuel == "biomass":
        return "biomass"
    if fuel == "imports":
        return "imports"
    return "other"
