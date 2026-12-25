"""Download daily weather for the period in the GridGreen database and save it to CSV.

Needs WEATHER_API_KEY in .env. Run: uv run python scripts/fetch_weather.py
"""

from __future__ import annotations

import argparse
import sys

from gridgreen import database
from gridgreen.config import WEATHER_CSV, get_settings, get_weather_api_key
from gridgreen.weather import WeatherError, clean_weather, fetch_weather, validate_weather


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--location", default="Leeds,UK")
    p.add_argument("--force", action="store_true", help="download again even if the CSV exists")
    args = p.parse_args(argv)

    if WEATHER_CSV.exists() and not args.force:
        print(f"{WEATHER_CSV} already exists. Use --force to download it again.")
        return 0
    try:
        key = get_weather_api_key()
        with database.connect(get_settings().db_path, read_only=True) as con:
            start, end = con.execute(
                "SELECT min(interval_start_utc)::DATE, max(interval_start_utc)::DATE FROM carbon_intensity"
            ).fetchone()
        print(f"Fetching {args.location} weather, {start} to {end}...")
        good, bad = validate_weather(fetch_weather(args.location, start, end, key))
    except (RuntimeError, WeatherError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for reason in bad:
        print(f"Rejected {reason}")
    if not good:
        print("Error: no valid days were returned, so nothing was saved.", file=sys.stderr)
        return 1
    df = clean_weather(good)
    WEATHER_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(WEATHER_CSV, index=False)
    print(f"Saved {len(df)} days to {WEATHER_CSV} ({len(bad)} rejected)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
