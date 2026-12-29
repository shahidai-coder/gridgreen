# Data model

Validation rules, tables and definitions. Back to the [README](../README.md).

## Validation rules

| Rule | Implementation |
|---|---|
| Required fields and types | Pydantic models `IntensityRecord`, `GenerationRecord` |
| Timezone-aware timestamps, converted to UTC | `AwareDatetime` + `to_aligned_utc` |
| Half-hour alignment (:00 or :30, zero seconds) | `schemas.to_aligned_utc` |
| Interval exactly 30 minutes | `_Interval._thirty_minutes` |
| Intensity within 0–1000 gCO₂/kWh (inclusive) | `Field(ge=0, le=1000)` plus a DuckDB `CHECK` constraint |
| A record needs a forecast or an actual | `IntensityRecord._has_a_value` |
| Index is a known NESO band | `IntensityValues._normalise_index` |
| Fuel shares within 0–100%, finite | `FuelShare` |
| No duplicate fuels within a half-hour | `GenerationRecord._complete_distribution` |
| Shares sum to 100 ± 1 pp | Same validator. Applied because the API presents a complete percentage distribution rounded to 0.1. |
| An actual of exactly 0 gCO₂/kWh is impossible while fossil or biomass plants supply ≥ 1% of generation | `IntensityMixCheck`, applied by `validate.cross_validate_intensity` once both records of a half-hour are known |
| Unknown fuels | Kept, lower-cased, grouped as *other*, never discarded |
| Exact duplicate payloads | Counted, not re-validated |

Every rejected record is stored in `rejected_records` with a stable reason category, the full Pydantic
error list (JSON), the raw payload, the source URL, the first and last run IDs, and a sighting count.
Re-running does not duplicate rejections.

**Why the cross-dataset rule exists.** The first full load accepted `actual = 0` for 6 August 2026,
11:00 UTC (forecast 62), although gas supplied 7.4% and biomass 8.1% of generation in that half-hour. The
value is inside the 0–1000 range, so a per-record check cannot catch it; it is only wrong next to the fuel
mix. Biomass has the lowest emission factor of the emitting fuels (about 120 gCO₂/kWh in NESO's methodology),
so even 1% of it adds more than 1 gCO₂/kWh and the result cannot round to 0. The record is now in
`rejected_records`, and that half-hour is reported as missing rather than replaced with an estimate. The
rule is deliberately narrow: the two neighbouring readings (34 and 41 against a forecast of 62) look low
but are physically possible, so they are kept.

## Database schema

| Table | Key | Contents |
|---|---|---|
| `carbon_intensity` | `interval_start_utc` | `interval_end_utc`, `forecast`, `actual`, `intensity_index`, `source`, `run_id`, `loaded_at` |
| `generation_mix` | (`interval_start_utc`, `fuel`) | `perc`, `source`, `run_id`, `loaded_at` (long format) |
| `pipeline_runs` | `run_id` | status, range, request count, chunk failures, extracted/accepted/rejected/new counts per dataset, duplicates removed, missing intervals, message |
| `rejected_records` | `record_id` (hash of dataset + payload) | dataset, interval, reason, error details, raw payload, source URL, first/last run, times seen |
| `forecast_snapshots` | (`run_id`, `interval_start_utc`) | `retrieved_at`, `forecast`, `horizon_minutes` |
| `dataset_metadata` | `key` | `source` = `neso_api` or `synthetic_demo` |

### Analytical definitions
* **Time.** The key is the UTC half-hour start. UK local time (`Europe/London`) is derived for analysis only.
  A local day has **46** half-hours on the March change, **50** in October, and 48 otherwise.
* **Seasons** (meteorological): Winter = Dec–Feb, Spring = Mar–May, Summer = Jun–Aug, Autumn = Sep–Nov.
* **Zero-carbon** = hydro, nuclear, solar, wind. **Fossil** = coal, gas (and oil if ever reported).
  **Biomass** has a non-zero NESO emission factor and **imports** carry unknown foreign generation, so both
  are reported separately.
* **Forecast error** = forecast − actual. Positive bias means over-forecast.
