"""Shared Streamlit building blocks: data access, filters and page chrome.

The dashboard only ever opens DuckDB read-only. It never runs ETL, so a page
refresh can never duplicate data.
"""

from __future__ import annotations

import html
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from gridgreen import database
from gridgreen.analytics import select_period
from gridgreen.config import (
    API_DOCS_URL,
    ATTRIBUTION,
    DATA_SOURCE_DEMO,
    DEFAULT_DB_PATH,
    DEMO_DB_PATH,
    LICENCE_URL,
    LOCAL_TZ,
    PROJECT_ROOT,
)
from gridgreen.transform import build_analytical_frame, expected_slots
from gridgreen.ui.theme import (
    DEFAULT_DARK,
    THEME_KEY,
    global_css,
    pal,
    register_plotly_template,
    template_name,
)

FILTER_PREFIX = "gg_"


def day_month_year(d) -> str:
    """'1 Oct 2025'. Portable: the glibc 'no leading zero' strftime flag fails on Windows."""
    return f"{d.day} {d:%b %Y}"


# ----------------------------------------------------------------- data
@dataclass
class Dataset:
    db_path: str
    source: str | None
    frame: pd.DataFrame
    generation: pd.DataFrame
    runs: pd.DataFrame
    rejected: pd.DataFrame
    snapshots: pd.DataFrame
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def is_demo(self) -> bool:
        return self.source == DATA_SOURCE_DEMO

    @property
    def empty(self) -> bool:
        return self.frame.empty


def resolve_db_path() -> Path | None:
    configured = os.getenv("GRIDGREEN_DB_PATH")
    candidates = [Path(configured)] if configured else [DEFAULT_DB_PATH, DEMO_DB_PATH]
    return next((p for p in candidates if p.exists()), None)


@st.cache_data(show_spinner="Loading data from DuckDB", max_entries=4)
def _load(path: str, mtime: float) -> Dataset:  # mtime is part of the cache key
    con = database.connect(path, read_only=True)
    try:
        have = database.existing_tables(con)
        if "carbon_intensity" not in have:
            empty = pd.DataFrame()
            return Dataset(path, None, empty, empty, empty, empty, empty, {})
        intensity = database.read_intensity(con)
        generation = database.read_generation(con)
        return Dataset(
            db_path=path,
            source=database.get_metadata(con, "source"),
            frame=build_analytical_frame(intensity, generation),
            generation=generation,
            runs=database.read_runs(con),
            rejected=database.read_rejected(con),
            snapshots=database.read_snapshots(con) if "forecast_snapshots" in have else pd.DataFrame(),
            counts=database.table_counts(con),
        )
    finally:
        con.close()


def load_dataset() -> Dataset | None:
    path = resolve_db_path()
    if path is None:
        return None
    return _load(str(path), path.stat().st_mtime)


# ----------------------------------------------------------------- context
@dataclass
class Context:
    ds: Dataset
    start: date
    end: date
    frame: pd.DataFrame

    @property
    def period_label(self) -> str:
        return f"{day_month_year(self.start)} to {day_month_year(self.end)}"

    def expected_slot_count(self) -> int:
        s = pd.Timestamp(self.start).tz_localize(LOCAL_TZ)
        e = (pd.Timestamp(self.end) + pd.Timedelta(days=1)).tz_localize(LOCAL_TZ)
        return len(expected_slots(s.to_pydatetime(), e.to_pydatetime()))


def data_bounds(ds: Dataset) -> tuple[date, date]:
    return ds.frame["local_date"].min(), ds.frame["local_date"].max()


def get_context() -> Context | None:
    ds = load_dataset()
    if ds is None or ds.empty:
        return None
    lo, hi = data_bounds(ds)
    rng = st.session_state.get(f"{FILTER_PREFIX}range", (lo, hi))
    start, end = (rng[0], rng[1]) if isinstance(rng, (tuple, list)) and len(rng) == 2 else (lo, hi)
    start, end = max(start, lo), min(end, hi)
    return Context(ds=ds, start=start, end=end, frame=select_period(ds.frame, start, end))


# ----------------------------------------------------------------- chrome
def setup_page() -> None:
    # Set before pal() and before the toggle is drawn: an unset toggle would write False on the first run.
    st.session_state.setdefault(THEME_KEY, DEFAULT_DARK)
    assets = PROJECT_ROOT / "assets"
    st.set_page_config(
        page_title="GridGreen",
        page_icon=str(assets / "icon.svg"),
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    logo = "logo-dark.svg" if pal().name == "dark" else "logo.svg"  # light wordmark on the dark header
    st.logo(str(assets / logo), size="large")
    register_plotly_template()
    st.markdown(global_css(pal()), unsafe_allow_html=True)


def reset_filters() -> None:
    for key in [k for k in st.session_state if str(k).startswith(FILTER_PREFIX)]:
        del st.session_state[key]


def toolbar(ds: Dataset | None) -> None:
    """The controls that used to live in the sidebar, as one bar at the top of every page.

    Navigation itself sits in Streamlit's header (st.navigation(position="top")).
    """
    with st.container(key="gg_toolbar"):
        cols = st.columns([2, 1, 1, 3], vertical_alignment="center")
        if ds is not None and not ds.empty:
            lo, hi = data_bounds(ds)
            cols[0].date_input(
                "Period (UK local dates)",
                value=(lo, hi),
                min_value=lo,
                max_value=hi,
                key=f"{FILTER_PREFIX}range",
                format="DD/MM/YYYY",
                label_visibility="collapsed",
                help="Period (UK local dates)",
            )
            cols[1].button("Reset filters", on_click=reset_filters, width="stretch", key="gg_tb_reset")
        cols[2].toggle(
            "Dark mode",
            key=THEME_KEY,
            help="Switches GridGreen's colours for this browser session.",
        )
        if ds is not None:
            cols[3].markdown(
                f'<div class="gg-db">Database <code>{html.escape(Path(ds.db_path).name)}</code></div>',
                unsafe_allow_html=True,
            )


sidebar = toolbar  # old name, kept so external scripts that import it keep working


def _fmt_ts(ts: pd.Timestamp | None) -> str:
    if ts is None or pd.isna(ts):
        return "unknown"
    local = pd.Timestamp(ts).tz_convert(LOCAL_TZ)
    return f"{day_month_year(local)}, {local:%H:%M}"


def topbar(title: str, ctx: Context | None, lead: str = "") -> None:
    """Page title with one plain sentence on what the page answers, and the data status on the right."""
    meta = '<div class="gg-period">No data loaded</div>'
    if ctx is not None:
        last = ctx.ds.frame.loc[ctx.ds.frame["actual"].notna(), "interval_start_utc"].max()
        runs = ctx.ds.runs
        dot, run_txt = "warn", "no pipeline runs recorded"
        if not runs.empty:
            r = runs.iloc[0]
            dot = {"success": "", "partial": "warn"}.get(r["status"], "bad")
            run_txt = f"Last pipeline run {_fmt_ts(r['started_at'])} ({r['status']})"
        meta = (
            f'<div class="gg-period">{html.escape(ctx.period_label)} (UK local dates)</div>'
            f'<div><span class="gg-dot {dot}"></span>{html.escape(run_txt)}. Data to {_fmt_ts(last)}</div>'
        )
    lead_html = f'<p class="gg-lead">{html.escape(lead)}</p>' if lead else ""
    st.markdown(
        f'<div class="gg-topbar"><div><h1>{html.escape(title)}</h1>{lead_html}</div>'
        f'<div class="gg-meta">{meta}</div></div>',
        unsafe_allow_html=True,
    )
    if ctx is not None and ctx.ds.is_demo:
        st.markdown(
            '<div class="gg-demo"><b>Demonstration mode: synthetic data.</b> This database was generated '
            "by the offline demo generator, not the NESO API. Use it to explore the interface only; "
            "nothing shown here is a finding about the GB grid. Run the pipeline to load real data.</div>",
            unsafe_allow_html=True,
        )


def signed(x: float, decimals: int = 0) -> str:
    """Format with an explicit sign and a true minus character (U+2212)."""
    return f"{x:+.{decimals}f}".replace("-", "\u2212")


def plot(fig, **kwargs) -> None:
    """Show a Plotly figure in the current session's light or dark template.

    Background and font colours are also set on the figure itself: Streamlit's frontend fills
    paper_bgcolor from its own (light) theme whenever the figure leaves it unset.
    """
    p = pal()
    fig.update_layout(
        template=template_name(),
        paper_bgcolor=p.SURFACE,
        plot_bgcolor=p.SURFACE,
        font_color=p.TEXT,
    )
    st.plotly_chart(fig, **kwargs)


@dataclass(frozen=True)
class Kpi:
    label: str
    value: str
    unit: str = ""
    sub: str = ""


def kpi_row(*items: Kpi) -> None:
    """A row of stat cards in one grid, so every card shares the same height."""
    cards = []
    for k in items:
        unit = f"<small>{html.escape(k.unit)}</small>" if k.unit else ""
        sub = f'<div class="gg-kpi-sub">{html.escape(k.sub)}</div>' if k.sub else ""
        size = " gg-long" if len(k.value) > 12 else ""
        cards.append(
            f'<div class="gg-kpi"><div class="gg-kpi-label">{html.escape(k.label)}</div>'
            f'<div class="gg-kpi-value{size}">{html.escape(k.value)}{unit}</div>{sub}</div>'
        )
    st.markdown(f'<div class="gg-kpis">{"".join(cards)}</div>', unsafe_allow_html=True)


def _cell(value, fmt: str | None) -> str:
    if value is None or (not isinstance(value, (list, dict)) and pd.isna(value)):
        return "–"
    if isinstance(value, pd.Timestamp):
        return f"{day_month_year(value)}, {value:%H:%M}"
    text = fmt.format(value) if fmt else str(value)
    return text.replace("-", "\u2212") if fmt and text.startswith("-") else text


def table(df: pd.DataFrame, columns: dict[str, tuple[str, str | None]], max_height: int = 420) -> None:
    """A themed table: {column: (heading, number format or None)}.

    Streamlit draws st.dataframe on a canvas in its own configured theme, so it cannot follow the
    light/dark toggle. Every value is escaped, because rejected payloads hold raw API text.
    """
    numeric = {c for c in columns if pd.api.types.is_numeric_dtype(df[c])}
    long = {c for c in columns if c not in numeric and df[c].astype(str).str.len().max() > 60}

    def css(c: str) -> str:
        return ' class="num"' if c in numeric else ' class="wide"' if c in long else ""

    head = "".join(f"<th{css(c)}>{html.escape(label)}</th>" for c, (label, _) in columns.items())
    body = "".join(
        "<tr>"
        + "".join(
            f"<td{css(c)}>{html.escape(_cell(v, fmt))}</td>"
            for v, (c, (_, fmt)) in zip(row, columns.items(), strict=True)
        )
        + "</tr>"
        for row in df[list(columns)].itertuples(index=False, name=None)
    )
    # st.html, not st.markdown: raw payloads must never be read as Markdown.
    st.html(
        f'<div class="gg-table" tabindex="0" style="max-height:{max_height}px">'
        f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def note(text: str) -> None:
    st.markdown(f'<p class="gg-note">{text}</p>', unsafe_allow_html=True)


def empty_state(title: str, body: str) -> None:
    st.markdown(
        f'<div class="gg-empty"><h3>{html.escape(title)}</h3><p>{body}</p></div>', unsafe_allow_html=True
    )


def no_data_state() -> None:
    empty_state(
        "No data loaded yet",
        "Load real data with <code>python scripts/run_pipeline.py --start 2025-10-01</code>, "
        "then refresh this page. To explore the interface offline, build the synthetic demo database "
        "with <code>python scripts/build_demo_db.py</code>.",
    )


def footer() -> None:
    st.markdown(
        f'<div class="gg-footer">{html.escape(ATTRIBUTION)} '
        f'<a href="{LICENCE_URL}" target="_blank">Licence</a>. '
        f'<a href="{API_DOCS_URL}" target="_blank">API documentation</a>. '
        "Historical analysis only; nothing here is a live measurement or a prediction.</div>",
        unsafe_allow_html=True,
    )


def csv_download(df: pd.DataFrame, label: str, file_name: str, key: str) -> None:
    out = df.copy()
    for col in out.columns:
        if isinstance(out[col].dtype, pd.DatetimeTZDtype):
            out[col] = out[col].dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    st.download_button(
        label,
        out.to_csv(index=False).encode(),
        file_name=file_name,
        mime="text/csv",
        key=key,
        on_click="ignore",
    )


def fmt_local(ts: pd.Timestamp | None) -> str:
    return _fmt_ts(ts)
