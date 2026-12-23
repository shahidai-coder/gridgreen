"""Design tokens, global CSS and the Plotly template for GridGreen."""

from __future__ import annotations

import threading
from dataclasses import dataclass

import plotly.graph_objects as go
import plotly.io as pio

# ============================================================================
# PALETTE "Clean to carbon": the single place to change GridGreen's colours.
# Neutral graphite for every surface, so the data carries the colour. The two
# colours come from the subject: sea teal for clean wind and water power, ember
# for burnt gas. They are the two ends of INTENSITY_SCALE, and the accent is the
# clean end, so teal always means "cleanest" or "selected" and nothing else.
# Teal to ember stays readable with red-green colour blindness (tested).
# Mirrored in .streamlit/config.toml and assets/*.svg (tests/test_theme.py).
# ============================================================================
FONT_STACK = "'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
MONO_STACK = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FUEL_ORDER = ["nuclear", "wind", "solar", "hydro", "biomass", "imports", "other", "storage", "gas", "coal"]

DEFAULT_DARK = True  # GridGreen opens in dark mode; the toggle still switches it per session
THEME_KEY = "theme_dark"  # session_state key of the toggle (no "gg_" prefix: Reset keeps it)


@dataclass(frozen=True)
class Palette:
    name: str
    CANVAS: str  # page background
    SURFACE: str  # cards and charts
    SURFACE_2: str  # raised: active row, input, selected segment
    BORDER: str  # hairlines, primary text at about 8%
    GRID: str  # chart gridlines
    TEXT: str
    TEXT_2: str  # secondary text
    TEXT_3: str  # muted: meta and captions only
    ACCENT: str  # clean end of the scale: cleanest value, selection, links
    ON_ACCENT: str
    ACCENT_BG: str  # quiet accent tint behind a highlighted range
    DIRTY: str  # carbon-intensive end of the scale
    BAR: str  # neutral chart marks, so the accent can lead
    WARNING: str
    ERROR: str
    BUTTON: str  # primary button: off-white on dark, near-black on light
    ON_BUTTON: str
    DEMO_BG: str
    DEMO_BORDER: str
    DEMO_TEXT: str
    FUEL_COLORS: dict
    INTENSITY_SCALE: list


# Fuels are grouped by hue: cool colours are zero-carbon, warm colours emit, greys are unknown or mixed.
# Design choices for readability, not official NESO colours.
LIGHT = Palette(
    name="light",
    CANVAS="#F5F5F6",
    SURFACE="#FFFFFF",
    SURFACE_2="#EDEDEF",
    BORDER="#E6E6E8",
    GRID="#EEEEEF",
    TEXT="#171717",
    TEXT_2="#525252",
    TEXT_3="#66666B",
    ACCENT="#17705D",
    ON_ACCENT="#FFFFFF",
    ACCENT_BG="#E3F1ED",
    DIRTY="#B5481C",
    BAR="#B4B4BA",
    WARNING="#A66A00",
    ERROR="#C0392F",
    BUTTON="#171717",
    ON_BUTTON="#FFFFFF",
    DEMO_BG="#FBF1E6",
    DEMO_BORDER="#EBCFAE",
    DEMO_TEXT="#7A3A12",
    FUEL_COLORS={
        "wind": "#17705D",
        "nuclear": "#5B7C99",
        "solar": "#E0B84C",
        "hydro": "#7DB9C9",
        "biomass": "#9A8A4F",
        "gas": "#CC5F2E",
        "coal": "#6B3A24",
        "imports": "#A9A9B0",
        "other": "#C9C9CE",
        "storage": "#85858B",
        "zero_carbon": "#17705D",
        "fossil": "#B5481C",
    },
    INTENSITY_SCALE=[
        [0.0, "#1F7F6B"],
        [0.25, "#8CC3B4"],
        [0.5, "#EFE6D2"],
        [0.75, "#E0A273"],
        [1.0, "#BF4F20"],
    ],
)

DARK = Palette(
    name="dark",
    CANVAS="#141415",
    SURFACE="#1C1C1E",
    SURFACE_2="#29292C",
    BORDER="#2E2E31",
    GRID="#29292C",
    TEXT="#EDEDED",
    TEXT_2="#A6A6AB",
    TEXT_3="#909096",
    ACCENT="#5FBFA6",
    ON_ACCENT="#0E1F1A",
    ACCENT_BG="#1C2E29",
    DIRTY="#E17F4E",
    BAR="#5C5C63",
    WARNING="#D9A441",
    ERROR="#EB6A62",
    BUTTON="#EDEDED",
    ON_BUTTON="#171717",
    DEMO_BG="#2B2018",
    DEMO_BORDER="#573A24",
    DEMO_TEXT="#F0C9A8",
    FUEL_COLORS={
        "wind": "#5FBFA6",
        "nuclear": "#7C9CB8",
        "solar": "#E3C268",
        "hydro": "#9BD0DD",
        "biomass": "#A8995F",
        "gas": "#DB7443",
        "coal": "#8A5138",
        "imports": "#77777E",
        "other": "#55555B",
        "storage": "#96969C",
        "zero_carbon": "#5FBFA6",
        "fossil": "#E17F4E",
    },
    INTENSITY_SCALE=[
        [0.0, "#3FA48C"],
        [0.25, "#8FC2B2"],
        [0.5, "#DDD2BA"],
        [0.75, "#DE9A6B"],
        [1.0, "#D2622F"],
    ],
)


# The Overview's day scene has three lights instead of the two page themes, blended by the height of the sun.
# White text sits on sky_top and sky_mid, so both stay dark enough for it in all three (tested).
SCENES = {
    "day": {
        "sky_top": "#28586A",
        "sky_mid": "#41778A",
        "sky_low": "#D8DCC8",
        "sun": "#FFF3CF",
        "sea": "#6FA0A3",
        "hill_back": "#7FA596",
        "hill_mid": "#4F8170",
        "hill_front": "#2C5B4D",
        "metal": "#F7F8F4",
        "wire": "#E3EBE2",
        "house": "#E9E4D6",
        "roof": "#9C5B3E",
        "window": "#7C97A0",
        "panel": "#1E3A4C",
        "cloud": "#F1F3EC",
    },
    "dusk": {
        "sky_top": "#22344A",
        "sky_mid": "#645468",
        "sky_low": "#EFA267",
        "sun": "#FFD9A0",
        "sea": "#8C6A66",
        "hill_back": "#6A5A66",
        "hill_mid": "#40474F",
        "hill_front": "#1F2E33",
        "metal": "#F3DCC6",
        "wire": "#E2BFA6",
        "house": "#8D7468",
        "roof": "#4E3A3A",
        "window": "#FFD38A",
        "panel": "#1B2836",
        "cloud": "#D79A84",
    },
    "night": {
        "sky_top": "#0A131B",
        "sky_mid": "#10222D",
        "sky_low": "#23434D",
        "sun": "#E9E6D8",
        "sea": "#17323C",
        "hill_back": "#16303A",
        "hill_mid": "#10252C",
        "hill_front": "#0A191E",
        "metal": "#A9BABC",
        "wire": "#6F898D",
        "house": "#1C2F36",
        "roof": "#122128",
        "window": "#FFCF7A",
        "panel": "#0C1A22",
        "cloud": "#25404A",
    },
}


def is_dark() -> bool:
    """Dark mode for the current Streamlit session (False outside a running app)."""
    try:
        import streamlit as st
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        if get_script_run_ctx(suppress_warning=True) is None:
            return False
        return bool(st.session_state.get(THEME_KEY, DEFAULT_DARK))
    except Exception:
        return False


def pal() -> Palette:
    """The palette of the *current session*, so one viewer switching never changes another viewer's page."""
    return DARK if is_dark() else LIGHT


class _ActivePalette:
    """Attribute access resolves against the current session's palette: P.TEXT, P.ACCENT..."""

    def __getattr__(self, name: str):
        return getattr(pal(), name)


P = _ActivePalette()


def template_name() -> str:
    return f"gridgreen_{pal().name}"


def fuel_color(fuel: str) -> str:
    p = pal()
    return p.FUEL_COLORS.get(fuel, p.TEXT_3)


def _template(p: Palette) -> go.layout.Template:
    axis = dict(
        gridcolor=p.GRID,
        linecolor=p.BORDER,
        zerolinecolor=p.BORDER,
        ticks="",
        tickfont=dict(family=MONO_STACK, size=11, color=p.TEXT_3),
        title_font=dict(size=12, color=p.TEXT_3),
        automargin=True,  # reserve room for tick labels (Streamlit's own theme used to do this)
        title_standoff=12,
    )
    fc = p.FUEL_COLORS
    return go.layout.Template(
        layout=go.Layout(
            font=dict(family=FONT_STACK, size=13, color=p.TEXT),
            title=dict(
                font=dict(family=FONT_STACK, size=15, color=p.TEXT, weight=500),
                x=0,
                xanchor="left",
                y=0.97,
                yanchor="top",
                pad=dict(l=24, t=8),
            ),
            paper_bgcolor=p.SURFACE,
            plot_bgcolor=p.SURFACE,
            colorway=[p.ACCENT, p.DIRTY, fc["nuclear"], fc["solar"], fc["hydro"], fc["biomass"], p.BAR],
            xaxis={**axis, "showgrid": False},
            yaxis=axis,
            hoverlabel=dict(
                bgcolor=p.SURFACE_2, bordercolor=p.BORDER, font=dict(family=FONT_STACK, color=p.TEXT)
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.0,
                xanchor="left",
                x=0,
                font=dict(size=12, color=p.TEXT_2),
                bgcolor="rgba(0,0,0,0)",
            ),
            margin=dict(l=24, r=24, t=88, b=24),
            hovermode="x unified",
        )
    )


_TEMPLATE_LOCK = threading.Lock()


def register_plotly_template() -> None:
    """Register light and dark templates once per process; light is the default (notebook, exports).

    Both palettes are registered together, so one registration serves every session; the lock stops
    two sessions starting at the same moment from registering twice.
    """
    with _TEMPLATE_LOCK:
        if "gridgreen_dark" in pio.templates and "gridgreen" in pio.templates:
            return
        for p in (LIGHT, DARK):
            pio.templates[f"gridgreen_{p.name}"] = _template(p)
        pio.templates["gridgreen"] = pio.templates["gridgreen_light"]
        pio.templates.default = "gridgreen"


def font_faces(base: str) -> str:
    """@font-face rules for the self-hosted IBM Plex files in static/. `base` is the path to that folder."""
    faces = (
        ("IBM Plex Sans", 400, "IBMPlexSans-Regular"),
        ("IBM Plex Sans", 500, "IBMPlexSans-Medium"),
        ("IBM Plex Mono", 400, "IBMPlexMono-Regular"),
    )
    return "\n".join(
        f"@font-face {{ font-family: '{family}'; font-weight: {weight}; font-display: swap; "
        f"src: url('{base}/{name}.woff2') format('woff2'); }}"
        for family, weight, name in faces
    )


def global_css(p: Palette) -> str:
    """All page CSS for one palette. Injected on every run so the dark-mode toggle applies at once.

    Selectors are Streamlit 1.66's own data-testid attributes. Streamlit styles its elements with class
    selectors, so overrides need .stApp plus !important to win. Spacing sits on a 4px grid.
    """
    ease = "cubic-bezier(.22,1,.36,1)"
    return f"""
<style>
{font_faces("app/static")}
:root {{ color-scheme: {p.name}; }}
html, body, .stApp, .stApp p, .stApp span, .stApp div, .stApp label, .stApp li, .stApp a,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp button, .stApp input, .stApp select, .stApp textarea {{
  font-family: {FONT_STACK} !important;
}}
/* Keep Streamlit's icon font (otherwise icon names render as raw text) and monospace code. */
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded, [data-testid="stIconMaterial"] {{
  font-family: "Material Symbols Rounded" !important;
}}
.stApp code, .stApp pre, .stApp code span, .stApp .gg-mono {{ font-family: {MONO_STACK} !important; }}

/* ---------- surfaces and text ----------
   Pinned explicitly, so the page stays coherent when the browser has another Streamlit theme cached. */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: {p.CANVAS} !important; color: {p.TEXT}; }}
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp li, [data-testid="stWidgetLabel"] p {{ color: {p.TEXT}; }}
/* Top padding leaves room for Streamlit's toolbar, which is taller on Community Cloud than locally. */
.block-container {{ padding: 80px 32px 48px; max-width: 1360px; }}
.stApp h1 {{ font-size: 36px !important; font-weight: 500 !important; line-height: 1.15; letter-spacing: 0; }}
.stApp h2 {{ font-size: 20px !important; font-weight: 500 !important; line-height: 1.3; letter-spacing: 0; margin-top: 16px; }}
.stApp h3 {{ font-size: 18px !important; font-weight: 500 !important; line-height: 1.3; letter-spacing: 0; padding: 24px 0 12px; }}
.stApp p, .stApp li {{ font-size: 15px; line-height: 24px; }}
.stApp [data-testid="stMarkdownContainer"] > p, .stApp [data-testid="stMarkdownContainer"] > ul,
.stApp [data-testid="stMarkdownContainer"] > ol {{ max-width: 76ch; }}
.stApp strong, .stApp b {{ font-weight: 500; }}
.stApp a {{ color: {p.ACCENT} !important; text-underline-offset: 3px; }}
.stApp [data-testid="stCaptionContainer"] p, .stApp small {{ color: {p.TEXT_3}; font-size: 13px; line-height: 20px; opacity: 1; }}
.stApp [data-testid="stCaptionContainer"] {{ opacity: 1; }}
.stApp [data-testid="stMarkdownContainer"] code {{ background: {p.SURFACE_2}; color: {p.TEXT}; font-size: 13px; border-radius: 4px; }}

/* ---------- navigation: in the header; on narrow screens Streamlit moves it into the sidebar ---------- */
[data-testid="stHeader"] {{ background: {p.CANVAS} !important; border-bottom: 1px solid {p.BORDER}; }}
[data-testid="stTopNav"] {{ gap: 4px; }}
[data-testid="stTopNavLink"] {{ border-radius: 8px !important; padding: 8px 12px !important; transition: background-color 150ms {ease}; }}
[data-testid="stTopNavLink"] p {{ display: block !important; margin: 4px 0 !important; font-size: 14px !important; line-height: 20px; font-weight: 400; color: {p.TEXT_2} !important; }}
[data-testid="stTopNavLink"] [data-testid="stIconMaterial"] {{ color: {p.TEXT_3} !important; font-size: 18px !important; }}
[data-testid="stTopNavLink"]:hover {{ background: {p.SURFACE} !important; }}
[data-testid="stTopNavLink"][aria-current="page"] {{ background: {p.SURFACE_2} !important; }}
[data-testid="stTopNavLink"][aria-current="page"] p {{ color: {p.TEXT} !important; font-weight: 500; }}
[data-testid="stTopNavLink"][aria-current="page"] [data-testid="stIconMaterial"] {{ color: {p.TEXT_2} !important; }}
section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {{ background: {p.SURFACE} !important; }}
section[data-testid="stSidebar"] {{ border-right: 1px solid {p.BORDER}; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ border-radius: 8px; min-height: 40px; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{ color: {p.TEXT_2} !important; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background: {p.SURFACE_2}; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{ color: {p.TEXT} !important; font-weight: 500; }}

/* ---------- controls: 8px radius, one hairline, raised surface when selected ---------- */
.stApp [data-baseweb="input"], .stApp [data-baseweb="select"] > div, .stApp [data-baseweb="base-input"],
.stApp [data-testid="stDateInputField"], .stApp [data-testid="stSelectbox"] > div > div,
.stApp [data-testid="stNumberInputContainer"] {{
  background: {p.SURFACE} !important; border-color: {p.BORDER} !important; border-radius: 8px !important; }}
.stApp [data-testid="stDateInputField"] {{ border: 1px solid {p.BORDER} !important; }}
.stApp [data-testid="stNumberInput"] input {{ background: {p.SURFACE} !important; }}
.stApp [data-baseweb="input"] input, .stApp [data-baseweb="select"] div, .stApp [data-testid="stDateInputField"] *,
.stApp [data-testid="stSelectbox"] *, .stApp [data-testid="stNumberInput"] input {{
  color: {p.TEXT} !important; -webkit-text-fill-color: {p.TEXT}; font-variant-numeric: tabular-nums; }}
.stApp [data-testid="stNumberInput"] button {{ background: {p.SURFACE_2} !important; color: {p.TEXT} !important; }}
[role="listbox"], [data-baseweb="menu"], [data-baseweb="popover"] > div {{ background: {p.SURFACE_2} !important; color: {p.TEXT} !important; }}
[role="option"] {{ color: {p.TEXT} !important; }}
.stApp button[kind="secondary"], .stApp [data-testid="stDownloadButton"] button {{
  background: {p.SURFACE} !important; color: {p.TEXT} !important; border: 1px solid {p.BORDER} !important;
  border-radius: 8px !important; min-height: 40px; padding: 0 16px !important;
  transition: background-color 150ms {ease}, transform 150ms {ease}; }}
.stApp button[kind="secondary"] p, .stApp [data-testid="stDownloadButton"] button p {{ font-size: 14px; color: {p.TEXT} !important; }}
.stApp button[kind="secondary"]:hover, .stApp [data-testid="stDownloadButton"] button:hover {{ background: {p.SURFACE_2} !important; }}
.stApp button[kind="secondary"]:active, .stApp [data-testid="stDownloadButton"] button:active {{ transform: scale(.98); }}
.stApp [data-testid="stButtonGroup"] button {{
  background: transparent !important; border: 1px solid {p.BORDER} !important; border-radius: 8px !important;
  min-height: 36px; margin-right: 4px; transition: background-color 150ms {ease}; }}
.stApp [data-testid="stButtonGroup"] button p {{ font-size: 14px; color: {p.TEXT_2} !important; font-weight: 400; }}
.stApp [data-testid="stButtonGroup"] button:hover {{ background: {p.SURFACE} !important; }}
.stApp [data-testid="stButtonGroup"] button[aria-checked="true"], .stApp [data-testid="stButtonGroup"] button[aria-pressed="true"] {{
  background: {p.SURFACE_2} !important; border-color: {p.TEXT_3} !important; }}
.stApp [data-testid="stButtonGroup"] button[aria-checked="true"] p, .stApp [data-testid="stButtonGroup"] button[aria-pressed="true"] p {{
  color: {p.TEXT} !important; font-weight: 500; }}
.stApp [data-testid="stWidgetLabel"] p {{ font-size: 13px; line-height: 20px; color: {p.TEXT_2}; }}
.stApp [data-testid="stAlert"] {{ background: {p.SURFACE}; color: {p.TEXT}; border: 1px solid {p.BORDER}; border-radius: 12px; }}
.stApp [data-testid="stAlert"] > div {{ background: transparent !important; }}
/* Streamlit's own widgets take their colours from the dark config; repeat them here for light mode. */
.stApp [data-testid="stTooltipIcon"] svg {{ stroke: {p.TEXT_3} !important; }}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"]) > div:first-of-type {{ background: {p.BAR}; }}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"]:checked) > div:first-of-type {{ background: {p.ACCENT}; }}
.stApp [data-testid="stSlider"] [data-rac]:has(> div > input[type="range"]) {{ background: {p.TEXT}; }}
div[data-testid="stExpander"] details {{ border-radius: 16px; border-color: transparent; background: {p.SURFACE}; }}
:focus-visible {{ outline: 2px solid {p.ACCENT} !important; outline-offset: 2px; }}

/* ---------- filter bar and page header ---------- */
.st-key-gg_toolbar {{ margin-bottom: 8px; }}
.st-key-gg_toolbar button[kind="secondary"] {{ background: transparent !important; border-color: transparent !important; padding: 0 12px !important; }}
.st-key-gg_toolbar button[kind="secondary"] p {{ color: {p.TEXT_2} !important; }}
.st-key-gg_toolbar button[kind="secondary"]:hover {{ background: {p.SURFACE} !important; }}
[data-testid="stMarkdownContainer"]:has(> .gg-meta) {{ margin-bottom: 0; }}
.gg-topbar {{ margin: 8px 0 24px; }}
.stApp .gg-topbar h1 {{ margin: 0; padding: 0; }}
.stApp .gg-topbar .gg-lead {{ color: {p.TEXT_2}; font-size: 16px; line-height: 24px; margin: 8px 0 0; max-width: 72ch; }}
.gg-meta {{ color: {p.TEXT_3}; font-size: 13px; line-height: 20px; text-align: right; font-variant-numeric: tabular-nums; }}
.gg-meta .gg-period {{ color: {p.TEXT_2}; }}
.gg-dot {{ width: 8px; height: 8px; border-radius: 50%; background: {p.ACCENT}; display: inline-block; margin-right: 8px; }}
.gg-dot.warn {{ background: {p.WARNING}; }} .gg-dot.bad {{ background: {p.ERROR}; }}

/* ---------- stat cards: a label, a figure and what it compares to ---------- */
.gg-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(216px, 1fr)); background: {p.SURFACE}; border-radius: 16px;
  overflow: hidden; margin-bottom: 16px; }}
.gg-kpi {{ padding: 24px; min-width: 0; box-shadow: -1px -1px 0 {p.BORDER}; }}  /* hairlines between cells; the outer ones are clipped */
.gg-kpi-label {{ color: {p.TEXT_2}; font-size: 14px; line-height: 20px; }}
.gg-kpi-value {{ font-size: 28px; font-weight: 500; color: {p.TEXT}; line-height: 32px; margin-top: 8px; font-variant-numeric: tabular-nums; }}
.gg-kpi-value small {{ font-size: 14px; font-weight: 400; color: {p.TEXT_3}; margin-left: 6px; }}
.gg-kpi-value.gg-long {{ font-size: 20px; }}
.gg-kpi-sub {{ color: {p.TEXT_3}; font-size: 13px; line-height: 20px; margin-top: 8px; }}

/* ---------- tables, charts, notes ---------- */
.gg-table {{ background: {p.SURFACE}; border-radius: 16px; overflow: auto; margin-bottom: 8px; }}
.stApp .gg-table table {{ width: 100%; border-collapse: collapse; margin: 0; font-size: 14px; line-height: 20px; }}
.stApp .gg-table th, .stApp .gg-table td {{ border: 0; border-bottom: 1px solid {p.BORDER}; padding: 8px 16px; text-align: left; vertical-align: top;
  color: {p.TEXT}; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.stApp .gg-table th {{ position: sticky; top: 0; background: {p.SURFACE}; color: {p.TEXT_3}; font-weight: 400; font-size: 13px; }}
.stApp .gg-table tbody tr:last-child td {{ border-bottom: 0; }}
.stApp .gg-table tbody tr:hover td {{ background: {p.SURFACE_2}; }}
.stApp .gg-table .num {{ text-align: right; }}
.stApp .gg-table .wide {{ white-space: normal; min-width: 360px; overflow-wrap: anywhere; }}
[data-testid="stPlotlyChart"] .main-svg {{ background: transparent !important; }}
[data-testid="stPlotlyChart"] {{ background: {p.SURFACE}; border-radius: 16px; overflow: hidden; }}
.stApp p.gg-note {{ color: {p.TEXT_2}; font-size: 14px; line-height: 22px; max-width: 80ch; margin: 0 0 8px; }}
.gg-demo {{ background: {p.DEMO_BG}; border: 1px solid {p.DEMO_BORDER}; color: {p.DEMO_TEXT}; border-radius: 12px;
  padding: 12px 16px; font-size: 14px; line-height: 20px; margin-bottom: 16px; }}
.gg-empty {{ background: {p.SURFACE}; border-radius: 16px; padding: 24px; }}
.stApp .gg-empty h3 {{ margin: 0 0 8px; padding: 0; }}
.stApp .gg-empty p {{ color: {p.TEXT_2}; margin: 0; max-width: 72ch; }}
.gg-footer {{ color: {p.TEXT_3}; font-size: 13px; line-height: 20px; border-top: 1px solid {p.BORDER}; margin-top: 32px; padding-top: 16px; }}

@media (max-width: 760px) {{
  .block-container {{ padding: 72px 16px 32px; }}
  .stApp h1 {{ font-size: 28px !important; }}
  .gg-meta {{ text-align: left; }}
  /* Phones: Reset filters and Dark mode share one row, so the first chart starts higher. */
  .st-key-gg_toolbar [data-testid="stHorizontalBlock"] {{ flex-direction: row; flex-wrap: wrap; gap: 8px; }}
  .st-key-gg_toolbar [data-testid="stColumn"] {{ min-width: 0; flex: 1 1 100%; }}
  .st-key-gg_toolbar [data-testid="stColumn"]:nth-child(2), .st-key-gg_toolbar [data-testid="stColumn"]:nth-child(3) {{ flex: 1 1 40%; }}
  .gg-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .gg-kpi {{ padding: 16px; }}
  .gg-kpi-value {{ font-size: 24px; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
"""
