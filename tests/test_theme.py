"""Keep the colour scheme consistent and accessible.

theme.py is the single source of truth. Files that cannot import Python
(.streamlit/config.toml, the SVG logos) must mirror it, and text colours must
meet WCAG 2.1 contrast minimums.
"""

import re
import tomllib
from pathlib import Path

import pytest

from gridgreen.ui import theme

ROOT = Path(__file__).resolve().parents[1]


def contrast(a: str, b: str) -> float:
    def lum(h: str) -> float:
        c = [int(h.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


PAIRS = [
    ("TEXT", "CANVAS", 4.5),
    ("TEXT", "SURFACE", 4.5),
    ("TEXT", "SURFACE_2", 4.5),
    ("TEXT_2", "CANVAS", 4.5),
    ("TEXT_2", "SURFACE", 4.5),
    ("TEXT_2", "SURFACE_2", 4.5),
    ("TEXT_3", "CANVAS", 4.5),  # muted captions
    ("TEXT_3", "SURFACE", 4.5),
    ("ACCENT", "CANVAS", 4.5),  # links and the cleanest value
    ("ACCENT", "SURFACE", 4.5),
    ("ON_ACCENT", "ACCENT", 4.5),
    ("DIRTY", "SURFACE", 4.5),  # the most intensive value
    ("ON_BUTTON", "BUTTON", 4.5),
    ("DEMO_TEXT", "DEMO_BG", 4.5),
    ("ERROR", "SURFACE", 3.0),  # non-text UI
    ("WARNING", "SURFACE", 3.0),
]


@pytest.mark.parametrize("palette", [theme.LIGHT, theme.DARK], ids=["light", "dark"])
@pytest.mark.parametrize("fg,bg,minimum", PAIRS)
def test_colour_pairs_meet_wcag_contrast(palette, fg, bg, minimum):
    assert contrast(getattr(palette, fg), getattr(palette, bg)) >= minimum


def _deuteranopia(h: str) -> tuple[float, float, float]:
    """Simulated linear RGB for red-green colour blindness (Machado et al. 2009, severity 1.0)."""
    c = [int(h.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
    return (
        0.367322 * r + 0.860646 * g - 0.227968 * b,
        0.280085 * r + 0.672501 * g + 0.047413 * b,
        -0.011820 * r + 0.042940 * g + 0.968881 * b,
    )


@pytest.mark.parametrize("palette", [theme.LIGHT, theme.DARK], ids=["light", "dark"])
def test_clean_and_dirty_ends_differ_for_red_green_colour_blindness(palette):
    clean, dirty = (_deuteranopia(palette.INTENSITY_SCALE[i][1]) for i in (0, -1))
    # Blue-yellow vision separates them: ember has far less blue against red+green than teal has.
    assert clean[2] / (clean[0] + clean[1]) > 2.5 * dirty[2] / (dirty[0] + dirty[1])


def test_palettes_define_the_same_tokens():
    assert set(theme.LIGHT.FUEL_COLORS) == set(theme.DARK.FUEL_COLORS)


@pytest.mark.parametrize("scene", theme.SCENES)
def test_white_headline_is_readable_on_every_sky(scene):
    for sky in ("sky_top", "sky_mid"):
        assert contrast("#FFFFFF", theme.SCENES[scene][sky]) >= 4.5


def test_streamlit_config_mirrors_theme():
    cfg = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    assert cfg["primaryColor"].upper() == theme.DARK.ACCENT.upper()
    assert cfg["backgroundColor"].upper() == theme.DARK.CANVAS.upper()
    assert cfg["secondaryBackgroundColor"].upper() == theme.DARK.SURFACE.upper()
    assert cfg["textColor"].upper() == theme.DARK.TEXT.upper()


@pytest.mark.parametrize(
    "name,palette", [("logo.svg", theme.LIGHT), ("logo-dark.svg", theme.DARK), ("icon.svg", theme.DARK)]
)
def test_logos_use_brand_colours(name, palette):
    svg = (ROOT / "assets" / name).read_text(encoding="utf-8").upper()
    for token in ("TEXT", "ACCENT"):
        assert getattr(palette, token).upper() in svg, f"{name} should use {token}"


def test_fonts_are_self_hosted():
    for weight in ("IBMPlexSans-Regular", "IBMPlexSans-Medium", "IBMPlexMono-Regular"):
        assert (ROOT / "static" / f"{weight}.woff2").exists()
    for rel in ("theme.py", "animated.py", "pulse/index.html"):
        assert "fonts.googleapis" not in (ROOT / "src/gridgreen/ui" / rel).read_text(encoding="utf-8")


def test_no_hardcoded_colours_outside_theme():
    for rel in [
        "src/gridgreen/ui/animated.py",
        "src/gridgreen/ui/charts.py",
        "src/gridgreen/ui/components.py",
        "src/gridgreen/ui/pulse.py",
    ]:
        found = re.findall(r"#[0-9A-Fa-f]{6}\b", (ROOT / rel).read_text(encoding="utf-8"))
        assert not found, f"{rel} has hard-coded colours {found}; add them to theme.py"


def test_dark_logo_wordmark_is_readable_on_dark_header():
    svg = (ROOT / "assets" / "logo-dark.svg").read_text(encoding="utf-8").upper()
    assert theme.DARK.TEXT.upper() in svg
