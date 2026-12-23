from pathlib import Path

import pandas as pd
import streamlit as st

from gridgreen.config import LOCAL_TZ
from gridgreen.transform import detect_missing_intervals, slots_per_local_day
from gridgreen.ui import charts
from gridgreen.ui.components import (
    Kpi,
    csv_download,
    empty_state,
    fmt_local,
    footer,
    get_context,
    kpi_row,
    no_data_state,
    note,
    plot,
    table,
    topbar,
)
from gridgreen.ui.theme import P

ctx = get_context()
topbar(
    "Data quality",
    ctx,
    "Pipeline runs, missing half-hours and rejected records. Nothing is dropped without a record of why.",
)
if ctx is None:
    no_data_state()
    footer()
    st.stop()
ds = ctx.ds
runs = ds.runs

st.subheader("Pipeline runs")
if runs.empty:
    empty_state("No pipeline runs recorded", "Run scripts/run_pipeline.py to populate run metadata.")
else:
    latest = runs.iloc[0]
    ok = runs.loc[runs["status"] == "success"]
    kpi_row(
        Kpi("Latest run", str(latest["status"]).capitalize(), "", fmt_local(latest["started_at"])),
        Kpi("Last successful run", fmt_local(ok.iloc[0]["finished_at"]) if not ok.empty else "None"),
        Kpi(
            "Intensity records",
            f"{int(latest['intensity_accepted']):,}",
            "accepted",
            f"{int(latest['intensity_extracted']):,} extracted, {int(latest['intensity_rejected']):,} rejected, "
            f"{int(latest['intensity_new']):,} new",
        ),
        Kpi(
            "Generation records",
            f"{int(latest['generation_accepted']):,}",
            "accepted",
            f"{int(latest['generation_extracted']):,} extracted, {int(latest['generation_rejected']):,} rejected, "
            f"{int(latest['generation_new']):,} new fuel rows",
        ),
    )
    if latest["message"]:
        note(f"Run message: {latest['message']}")
    table(
        runs.head(50),
        {
            "run_id": ("Run", None),
            "status": ("Status", None),
            "started_at": ("Started (UTC)", None),
            "range_start_utc": ("Range start (UTC)", None),
            "range_end_utc": ("Range end (UTC)", None),
            "api_requests": ("API requests", "{:,.0f}"),
            "chunk_failures": ("Failed chunks", "{:,.0f}"),
            "intensity_extracted": ("Intensity extracted", "{:,.0f}"),
            "intensity_accepted": ("Accepted", "{:,.0f}"),
            "intensity_rejected": ("Rejected", "{:,.0f}"),
            "intensity_new": ("New", "{:,.0f}"),
            "generation_accepted": ("Generation accepted", "{:,.0f}"),
            "generation_rejected": ("Rejected", "{:,.0f}"),
            "duplicates_removed": ("Duplicates removed", "{:,.0f}"),
            "missing_intervals": ("Missing half-hours", "{:,.0f}"),
            "message": ("Message", None),
        },
    )

st.subheader("Completeness in the selected period")
s = pd.Timestamp(ctx.start).tz_localize(LOCAL_TZ).to_pydatetime()
e = (pd.Timestamp(ctx.end) + pd.Timedelta(days=1)).tz_localize(LOCAL_TZ).to_pydatetime()
f = ctx.frame
missing_actual = detect_missing_intervals(f, s, e, column="actual")
missing_gen = int(f["fuels_reported"].isna().sum()) if "fuels_reported" in f else len(f)
expected = slots_per_local_day(s, e)
present = f.dropna(subset=["actual"]).groupby("local_date").size()
daily = pd.DataFrame({"expected": expected, "present": present}).fillna(0)
daily["pct"] = daily["present"] / daily["expected"] * 100
kpi_row(
    Kpi(
        "Half-hours without an actual", f"{len(missing_actual):,}", "", f"of {int(expected.sum()):,} expected"
    ),
    Kpi("Half-hours without a generation mix", f"{missing_gen:,}", "", "left as missing, never imputed"),
    Kpi(
        "Duplicates removed",
        f"{int(runs['duplicates_removed'].sum()) if not runs.empty else 0:,}",
        "",
        "across all runs",
    ),
)
fig = charts.bar(
    daily.reset_index(names="date"),
    "date",
    "pct",
    "Daily completeness of estimated actuals",
    "Date (UK local)",
    "Half-hours with an actual (%)",
    hover_suffix="%",
)
fig.update_yaxes(range=[0, 105], nticks=5)
fig.update_layout(height=280, bargap=0)
plot(fig, width="stretch", theme=None)
note("Expected half-hours per day follow the UK clock: 46 on the March change, 50 in October, 48 otherwise.")
if len(missing_actual):
    miss = pd.DataFrame({"interval_start_utc": missing_actual})
    miss["interval_start_local"] = miss["interval_start_utc"].dt.tz_convert(LOCAL_TZ)
    with st.expander(f"List missing half-hours ({len(miss):,})"):
        table(
            miss,
            {"interval_start_utc": ("Start (UTC)", None), "interval_start_local": ("Start (UK local)", None)},
        )
        csv_download(
            miss, "Download missing intervals (CSV)", "gridgreen_missing_intervals.csv", "gg_dl_miss"
        )

st.subheader("Rejected records")
rej = ds.rejected
if rej.empty:
    note("No records have been rejected by validation.")
else:
    reasons = rej.groupby(["dataset", "reason"]).size().reset_index(name="records").sort_values("records")
    reasons["label"] = reasons["dataset"] + ": " + reasons["reason"]
    fig = charts.bar(
        reasons,
        "records",
        "label",
        "Rejection reasons (distinct payloads, all runs)",
        "Records",
        "",
        color=P.DIRTY,
    )
    fig.update_traces(
        orientation="h",
        x=reasons["records"],
        y=reasons["label"],
        width=0.4,
        hovertemplate="%{y}<br>%{x}<extra></extra>",
    )
    fig.update_xaxes(tickformat="d", nticks=min(int(reasons["records"].max()) + 1, 6))
    fig.update_layout(height=160 + 36 * len(reasons))
    plot(fig, width="stretch", theme=None)
    table(
        rej,
        {
            "dataset": ("Dataset", None),
            "interval_start_utc": ("Start (UTC)", None),
            "reason": ("Reason", None),
            "times_seen": ("Times seen", "{:,.0f}"),
            "first_run_id": ("First run", None),
            "source_url": ("Source URL", None),
            "raw_payload": ("Raw payload", None),
            "error_details": ("Error details", None),
        },
    )
    csv_download(rej, "Download rejected records (CSV)", "gridgreen_rejected.csv", "gg_dl_rej")

st.subheader("Stored data")
table(
    pd.DataFrame(ds.counts.items(), columns=["table", "rows"]),
    {"table": ("Table", None), "rows": ("Rows", "{:,.0f}")},
)
lo, hi = ds.frame["interval_start_utc"].min(), ds.frame["interval_start_utc"].max()
note(
    f"Coverage: {fmt_local(lo)} to {fmt_local(hi)} (UK local half-hour starts). Source tag: "
    f"<code>{ds.source}</code>. Database file: <code>{Path(ds.db_path).name}</code>."
)
footer()
