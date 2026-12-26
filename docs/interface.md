# Interface

Layout, colour and type choices of the dashboard. Back to the [README](../README.md).

* **Layout.** Page links are in the header and a filter bar (period, reset, dark mode) sits under it on
  every page. There is no sidebar on desktop; on phones Streamlit moves the links into its menu button.
* **Palette: clean to carbon.** Every surface is neutral graphite, so the data carries the colour. Sea teal is
  the clean end of the intensity scale and ember the carbon-intensive end. Teal is also the only accent, so it
  always means "cleanest" or "selected". Fuels are grouped by hue: cool colours (and solar's yellow) are
  zero-carbon, warm ones emit, greys are imports and other. A test checks that the two ends of the scale stay
  apart for viewers with red-green colour blindness.
* **Light and dark mode.** A toggle in the filter bar switches every colour for the current browser session:
  page CSS, Plotly templates, tables, the Overview component and the replay heatmap. Both palettes live in
  `src/gridgreen/ui/theme.py`, and tests check every text colour pair in both against WCAG contrast.
* **The 48-cell strip.** One typical day drawn as its 48 half-hours on the intensity scale, the unit the grid is
  measured in. It marks the best start time on the Overview.
* **"A day on the grid"** opens the Overview. 24 hours pass in about 24 seconds, in a loop, until Pause is pressed.
  The strip under it is a timeline: click or drag it to jump to a time. The energy on the power line takes the
  colour of the period's real average intensity for that half-hour. It starts paused for viewers whose system
  asks for reduced motion.
* **Type.** IBM Plex Sans, with IBM Plex Mono for axis labels, served from `static/` instead of a font CDN.
