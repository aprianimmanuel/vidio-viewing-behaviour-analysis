# Chart refactor spec (executive deck, 16:9, Zoom/Meet)

Module: `src/chart_style.py` (run `.venv/bin/python src/chart_style.py` for the self-check).

## Rules
1. figsize = Canva slot in inches (`SLOTS`), saved with `cs.save(fig, name)`: 300 dpi, white, no `bbox_inches="tight"`, so pixels = inches x 300 exactly. Text is 13 pt at that size, so it stays 13 pt on the slide when the PNG is placed at slot size (do not rescale in Canva).
2. Accent red `#E8174A` only on the focal category/finding; everything else slate `#64748B` / light `#CBD5E1`; text `#1F2937`. Use `cs.focal_colors(cats, focal)`.
3. Direct data labels (`cs.bar_labels`), no grid, no top/right spines, no in-chart headline or legend where labels suffice. The Canva headline is the title.
4. Display labels via `cs.label(raw)` everywhere (raw strings never reach an axis).
5. Ranked/Pareto charts: Top 10 + tail footnote via `cs.top_n_tail`, never tiny bars.
6. At most 2 panels per figure; prefer 1 message per figure.

## Label dictionary (`LABELS`, matched after lower-casing and stripping a trailing `-0.0` style version)
| raw | display |
|---|---|
| tv-android | Android TV |
| app-android | Android App |
| app-ios | iOS App |
| tv-tizen | Samsung TV (Tizen) |
| tv-webos | LG TV (webOS) |
| web-mobile | Mobile Web |
| web-desktop | Desktop Web |
| empty | No referrer / direct |
| others | Other referrers |

Unknown strings pass through unchanged.

## Figures to regenerate
Slot sizes: FULL 11.26x3.91, HALF 8.33x4.33 (the slide-17 slot), TALL 8.33x5.0 (ranked list, ~11 rows at 13 pt).

| name | source | slot in | px @300 | focal | change |
|---|---|---|---|---|---|
| top1_triage | src/top1pct_chart.py (done) | 11.26x3.38 | 3378x1014 | Anomalous bucket (0.4% IDs, 7.2% hours) | 2 panels -> 1 stacked bar; platform-share panel dropped (say it in the slide text if needed) |
| buffering_by_duration | src/confounding_charts.py (done) | 11.26x3.38 | 3378x1014 | >60m bucket | 3 panels -> 1; bars of plays with >30 s buffering by duration |
| weekday_weekend_waterfall | src/weekday_weekend_decomp.py, last figure block (done) | 11.26x3.91 | 3378x1173 | News embed / vod | 2 panels -> plays only; hours panel dropped |
| q4_autoplay_reliance | src/autoplay_chart.py (done) | 8.33x4.33 | 2499x1299 | Android App | stacked 3-series -> autoplay share of hours, sorted |
| q1_referrer_location | q1 nb cell 17 | 8.33x5.0 | 2499x1500 | Top referrer | split the 2 panels; Top 10 + tail footnote (snippet below); embed-by-platform becomes its own figure `q1_embed_by_platform` (add a SLOTS entry, HALF) |
| q1_titles | q1 nb cell 11 | 8.33x5.0 | 2499x1500 | #1 title | 2 panels -> 1 ranked Top 10 |
| q1_categories | q1 nb cell 10 | 8.33x4.33 | 2499x1299 | #1 category | 1 panel |
| q4_share_plays_watchers_hours | q4 nb cell 4 | 8.33x4.33 | 2499x1299 | Android App | platform names via label() |
| q4_intensity | q4 nb cell 5 | 11.26x3.91 | 3378x1173 | Android App | 4 panels -> max 2; or one figure per metric at HALF |
| q4_primary_loyal_overlap (a, b, c) | q4 nb cell 10 | 8.33x4.33 each | 2499x1299 each | Android App | 3 panels -> 3 figures, one message each |
| q4_daily, q4_hourly | q4 nb cell 12 | 11.26x3.91 each | 3378x1173 | peak day / hour | 2-panel -> single series each, one per slide |
| q4_robustness | q4 nb cell 15 | 8.33x4.33 | 2499x1299 | Android App | one series, labelled |
| q4_login | q4 nb cell 17 | 11.26x3.91 | 3378x1173 | Android App | 3 panels -> 2 max |
| q4_content_mix | q4 nb cell 7 | 8.33x4.33 | 2499x1299 | dominant content type | 1 panel |

The PDF "Slide 8" multi-panel lives in the Canva deck, not the pptx. Recommendation: one message per figure, at most 2 panels. For q4_primary_loyal_overlap, export the three panels as `q4_primary_loyal_overlap_a/_b/_c` and place each on its own slide (or three HALF slots on one slide with a one-line caption each).

## Notebook patch snippets
Setup cell (replace the rcParams block and `save` helper; notebooks run from the project root, so add `src` to the path):
```python
import sys; sys.path.insert(0, "src")
import chart_style as cs
cs.apply_style()
```
q1_referrer_location (cell 17, after `referrers = run_query(REFERRER_SQL)`; the 2-panel `plt.subplots` + `save("referrer_location")` block is replaced):
```python
ref = referrers.set_index("referrer_group").plays
top, n_tail, tail_sum, tail_note = cs.top_n_tail(ref, n=10, other_label="All other referrers")
top = top.iloc[::-1]  # largest on top
fig, ax = cs.new_fig("q1_referrer_location")
bars = ax.barh([cs.label(i) for i in top.index], top.values, color=cs.focal_colors(top.index, top.index[-1]))
cs.bar_labels(ax, bars, "{:,.0f}", horizontal=True)
ax.set_xlim(0, top.max() * 1.18); ax.set_xlabel("Plays")
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
if tail_note: cs.note(fig, tail_note)  # footnote, not a tiny bar
cs.save(fig, "q1_referrer_location")
```
Embed share by platform (own figure; add `"q1_embed_by_platform": HALF` to SLOTS):
```python
e = embed_by_platform.set_index("platform").embed_pct.sort_values()
fig, ax = cs.new_fig("q1_embed_by_platform")
bars = ax.barh([cs.label(i) for i in e.index], e.values, color=cs.focal_colors(e.index, e.index[-1]))
cs.bar_labels(ax, bars, "{:.1f}%", horizontal=True); ax.set_xlim(0, e.max() * 1.18); ax.set_xlabel("Embed share of plays (%)")
cs.save(fig, "q1_embed_by_platform")
```
Generic q4 platform bar (replace `bar_by_platform` + `save_figure`):
```python
def platform_bar(name, values, xlabel, fmt="{:,.1f}", focal="app-android"):
    v = values.sort_values()
    fig, ax = cs.new_fig(name)
    bars = ax.barh([cs.label(i) for i in v.index], v.values, color=cs.focal_colors(v.index, focal))
    cs.bar_labels(ax, bars, fmt, horizontal=True); ax.set_xlim(0, v.max() * 1.18); ax.set_xlabel(xlabel)
    cs.save(fig, name)
```
Other notebook figures: call `cs.new_fig(name)` instead of `plt.subplots(figsize=...)`, `cs.save(fig, name)` instead of `save(...)`, never `tight_layout`/`bbox_inches`. Note `cs.save` writes `figures/<name>.png` with the full name (the old q1 `save("x")` prefixed `q1_`), so pass `q1_...`/`q4_...` names.

## Not done / caveats
- Notebooks are untouched. Footnotes the old charts carried (Q4-cleaned 23.56M plays; tv-webos omitted for no usable duration; 14.93M VOD+catchup plays) are not in the new PNGs: put them in the Canva slide footer.
- The pptx updaters place figures at the old widths (`update_deck*.py`); re-run them or re-place the PNGs at the slot sizes above.
