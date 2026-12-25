"""Weather source and CSV export. No test here calls the real API."""

import datetime as dt

import httpx
import pandas as pd
import pytest

from gridgreen import config, database, load
from gridgreen.weather import (
    WeatherError,
    clean_weather,
    daily_intensity,
    fetch_weather,
    join_weather,
    validate_weather,
)

DAY = {"datetime": "2026-01-02", "temp": 4.5, "windspeed": 30.1, "solarradiation": 25.0}
RANGE = (dt.date(2026, 1, 1), dt.date(2026, 1, 2))


def _fetch(handler):
    return fetch_weather("Leeds,UK", *RANGE, "secret-key", transport=httpx.MockTransport(handler))


def test_request_carries_key_dates_and_metric_units():
    seen = {}

    def handler(request):
        seen["url"] = request.url
        return httpx.Response(200, json={"days": [DAY]})

    assert _fetch(handler) == [DAY]
    assert seen["url"].params["key"] == "secret-key"
    assert seen["url"].params["unitGroup"] == "metric"
    assert seen["url"].path.endswith("/2026-01-01/2026-01-02")


@pytest.mark.parametrize("status", [400, 401, 429, 500])
def test_errors_never_show_the_key(status):
    with pytest.raises(WeatherError) as exc:
        _fetch(lambda request: httpx.Response(status, text="secret-key"))
    assert "secret-key" not in str(exc.value)


def test_bad_days_are_rejected_with_a_reason():
    good, bad = validate_weather([DAY, {**DAY, "windspeed": -1}, {"datetime": "2026-01-03"}])
    assert len(good) == 1 and len(bad) == 2
    assert "windspeed" in bad[0]


def test_clean_sorts_and_removes_duplicates():
    good, _ = validate_weather([DAY, {**DAY, "datetime": "2026-01-01"}, {**DAY, "temp": 6}])
    df = clean_weather(good)
    assert df["date"].is_monotonic_increasing and len(df) == 2
    assert df["temp_c"].iloc[-1] == 6


def test_join_uses_complete_uk_days_only():
    slots = pd.date_range("2026-01-02", periods=60, freq="30min", tz="UTC")  # one full day and a part day
    intensity = pd.DataFrame({"interval_start_utc": slots, "actual": 100})
    assert len(daily_intensity(intensity)) == 1
    good, _ = validate_weather([DAY, {**DAY, "datetime": "2026-01-03"}])
    joined = join_weather(intensity, clean_weather(good))
    assert joined["intensity"].tolist() == [100.0]


def test_missing_key_gives_instructions(monkeypatch):
    monkeypatch.setenv("WEATHER_API_KEY", "your_key_here")
    with pytest.raises(RuntimeError, match=r"\.env"):
        config.get_weather_api_key()


def test_csv_export_is_utc_and_sorted(tmp_path):
    con = database.connect(tmp_path / "t.duckdb")
    database.init_schema(con)
    slots = pd.date_range("2026-07-01", periods=3, freq="30min", tz="UTC")[::-1]
    df = pd.DataFrame(
        {
            "interval_start_utc": slots,
            "interval_end_utc": slots + pd.Timedelta("30min"),
            "forecast": 100,
            "actual": 90,
            "intensity_index": "low",
        }
    )
    load.upsert_intensity(con, df, "run", "test", dt.datetime.now(dt.UTC))
    paths = load.export_csv(con, tmp_path / "csv")
    con.close()
    out = pd.read_csv(paths[0])
    assert out["interval_start_utc"].tolist()[0] == "2026-07-01 00:00:00+00"
    assert len(out) == 3
