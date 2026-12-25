"""Daily weather from the Visual Crossing Timeline API: extract, validate, clean, join.

The API key comes from .env and is never logged or put in an error message.
"""

from __future__ import annotations

import datetime as dt
from typing import Any
from urllib.parse import quote

import httpx
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from gridgreen.config import LOCAL_TZ

WEATHER_URL = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"
ELEMENTS = "datetime,temp,windspeed,solarradiation"
COLUMNS = ["date", "temp_c", "windspeed_kmh", "solarradiation_wm2"]
MIN_SLOTS_PER_DAY = 46  # the shortest UK day (March clock change) has 46 half-hours


class WeatherError(RuntimeError):
    """Raised when the weather API gives no usable response."""


class WeatherDay(BaseModel):
    """One day of weather. Limits are generous for Britain; values outside them are errors."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    date: dt.date = Field(alias="datetime")
    temp_c: float = Field(alias="temp", ge=-40, le=50, allow_inf_nan=False)
    windspeed_kmh: float = Field(alias="windspeed", ge=0, le=250, allow_inf_nan=False)
    solarradiation_wm2: float | None = Field(
        alias="solarradiation", default=None, ge=0, le=1000, allow_inf_nan=False
    )


def fetch_weather(
    location: str, start: dt.date, end: dt.date, api_key: str, transport: httpx.BaseTransport | None = None
) -> list[dict[str, Any]]:
    """Download daily weather for [start, end], both inclusive."""
    url = f"{WEATHER_URL}/{quote(location, safe='')}/{start:%Y-%m-%d}/{end:%Y-%m-%d}"
    params = {"unitGroup": "metric", "include": "days", "elements": ELEMENTS, "contentType": "json"}
    try:
        with httpx.Client(timeout=60, transport=transport) as client:
            response = client.get(url, params={**params, "key": api_key})
    except httpx.HTTPError as exc:
        raise WeatherError(f"Weather API request failed: {type(exc).__name__}") from None
    if response.status_code == 401:
        raise WeatherError("Weather API refused the key (HTTP 401). Check WEATHER_API_KEY in .env.")
    if response.status_code == 429:
        raise WeatherError("Daily weather allowance used up (HTTP 429). Try again tomorrow.")
    if response.status_code != 200:
        raise WeatherError(f"Weather API returned HTTP {response.status_code}.")
    try:
        body = response.json()
    except ValueError:
        raise WeatherError("Weather API returned a response that is not JSON.") from None
    days = body.get("days") if isinstance(body, dict) else None
    if not isinstance(days, list):
        raise WeatherError("Weather API response has no 'days' list.")
    return days


def validate_weather(days: list[dict[str, Any]]) -> tuple[list[WeatherDay], list[str]]:
    """Validate each day with Pydantic. Returns the good days and a reason for each bad one."""
    good, bad = [], []
    for day in days:
        try:
            good.append(WeatherDay.model_validate(day))
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(part) for part in first["loc"])
            label = day.get("datetime") if isinstance(day, dict) else "unknown day"
            bad.append(f"{label}: {where}: {first['msg']}")
    return good, bad


def clean_weather(days: list[WeatherDay]) -> pd.DataFrame:
    """Typed, sorted frame with one row per date."""
    df = pd.DataFrame([d.model_dump() for d in days], columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    return df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)


def daily_intensity(intensity: pd.DataFrame) -> pd.DataFrame:
    """Mean actual intensity per complete UK day."""
    df = intensity.dropna(subset=["actual"])
    local = pd.to_datetime(df["interval_start_utc"], utc=True).dt.tz_convert(LOCAL_TZ)
    grouped = df["actual"].astype("float64").groupby(local.dt.tz_localize(None).dt.normalize())
    out = grouped.agg(["mean", "size"]).rename_axis("date").reset_index()
    out = out.loc[out["size"] >= MIN_SLOTS_PER_DAY, ["date", "mean"]]
    return out.rename(columns={"mean": "intensity"}).reset_index(drop=True)


def join_weather(intensity: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    """One row per day that has both a complete intensity record and weather."""
    return daily_intensity(intensity).merge(weather, on="date", how="inner", validate="one_to_one")
