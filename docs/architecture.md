# Architecture

How GridGreen is put together. Back to the [README](../README.md).

```mermaid
flowchart LR
    API[(NESO Carbon<br/>Intensity API)] -->|14-day chunks,<br/>retries + backoff| E[Extract<br/>extract.py / api_client.py]
    E -->|raw JSON + source URL| V[Validate<br/>schemas.py / validate.py]
    V -->|rejected + reason| R[(rejected_records)]
    V -->|accepted models| T[Transform<br/>transform.py]
    T -->|dedupe, UTC keys,<br/>range filter, gaps| L[Load<br/>load.py]
    L -->|single transaction,<br/>ON CONFLICT upsert| DB[(DuckDB<br/>carbon_intensity<br/>generation_mix<br/>forecast_snapshots)]
    L --> RUNS[(pipeline_runs)]
    DB -->|read-only| NB[Jupyter EDA<br/>notebook]
    DB -->|read-only, cached| UI[Streamlit<br/>dashboard]
    DB -.->|optional| PQ[(Parquet)]
```

```
gridgreen/
├── app.py                     Streamlit entry point (top navigation, shared setup)
├── static/                    IBM Plex fonts, served by Streamlit
├── views/                     The seven dashboard pages (not "pages/": that name switches Streamlit to its old multipage mode)
├── src/gridgreen/
│   ├── config.py              Constants and every analytical definition
│   ├── api_client.py          HTTP client: timeouts, bounded retries, envelope checks
│   ├── extract.py             Chunked, failure-tolerant extraction
│   ├── schemas.py             Pydantic models (per record, and intensity checked against the fuel mix)
│   ├── validate.py            Two validation passes with rejection auditing
│   ├── transform.py           pandas normalisation, dedupe, joins, features
│   ├── database.py            DuckDB schema and read helpers
│   ├── load.py                Transactional idempotent upserts, CSV and Parquet export
│   ├── weather.py             Daily weather from a keyed API: extract, validate, clean, join
│   ├── pipeline.py            Orchestration and run logging
│   ├── analytics.py           Profiles, correlations, best-window search
│   ├── forecasting.py         MAE / RMSE / bias, snapshot alignment
│   ├── demo.py                SYNTHETIC data source for offline demos and tests
│   └── ui/                    Theme, charts, shared components
├── notebooks/                 gridgreen_eda.ipynb, weather_eda.ipynb
├── scripts/                   run_pipeline.py, fetch_weather.py, build_demo_db.py, build_notebook.py
├── tests/                     162 tests
├── docs/                      Architecture, data model and interface notes
└── .github/workflows/         ci.yml, refresh-data.yml
```

**Separation of concerns.** The dashboard opens DuckDB **read-only** and never runs ETL, so refreshing a
page cannot duplicate data. Data are cached per database file modification time, so a new pipeline run
appears on the next page load.

### Idempotency and restartability
* Primary keys: `carbon_intensity(interval_start_utc)` and `generation_mix(interval_start_utc, fuel)`.
* Loads use `INSERT … ON CONFLICT DO UPDATE`. `COALESCE` keeps an existing actual if a later payload omits
  it, and fills a missing actual once NESO publishes one.
* Each run is logged as `running` before work starts. All analytical writes happen in **one transaction**,
  so a crash leaves the previous state intact and the run is marked `failed` with the error.
* A failed 14-day chunk does not stop the others. The run is marked `partial` and lists the failed ranges.
  Re-running is always safe.
* **Incremental runs** resume from the last half-hour that has an estimated actual, so slots published
  later are refreshed.
* The pipeline refuses to write live API data into a database tagged as synthetic demo data, and vice versa.
* An upsert never deletes. If validation rejects a half-hour that an earlier run had loaded (for example
  after a rule is tightened), the stored row is removed in the same transaction, so a bad value cannot
  survive in the analytical table. The run message reports how many rows were removed.
