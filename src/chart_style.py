"""Shared chart style for the 16:9 executive deck (Zoom/Meet legibility).

Rules: figsize == Canva slot size in inches (SLOTS), saved at 300 dpi WITHOUT bbox_inches="tight" so the
pixel size is exact; >=13 pt text at that size; accent red only on the focal category; slate for the rest;
direct data labels, no grid, no top/right spines, no in-chart headline (the Canva headline is the title).
Usage: apply_style(); fig, ax = new_fig("q1_referrer_location"); ...; save(fig, "q1_referrer_location").
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG_DIR = Path(__file__).resolve().parent.parent / "figures"
DPI = 300
ACCENT, SLATE, LIGHT, TEXT = "#E8174A", "#64748B", "#CBD5E1", "#1F2937"
FONT = 13
H_LABEL_OFFSET_PT = 5  # gap between a horizontal bar end and its label
V_LABEL_OFFSET_PT = 4  # gap between a vertical bar top and its label

LABELS = {
    "tv-android": "Android TV",
    "app-android": "Android App",
    "app-ios": "iOS App",
    "tv-tizen": "Samsung TV (Tizen)",
    "tv-webos": "LG TV (webOS)",
    "web-mobile": "Mobile Web",
    "web-desktop": "Desktop Web",
    "empty": "No referrer / direct",
    "others": "Other referrers",
}
_VERSION = re.compile(r"-\d+(\.\d+)*$")  # "tv-android-0.0" -> "tv-android"

# Slot sizes in inches (deck is 20 x 11.25 in). FULL = full-width strip under the Canva headline,
# HALF = chart next to a text block (the 8.33x4.33 slot already used by slide 17), TALL = ranked list
# (Top 10 + tail needs ~11 rows at 13 pt). Notebook figures reuse these three so slots stay consistent.
FULL, HALF, TALL = (11.26, 3.91), (8.33, 4.33), (8.33, 5.0)
SLOTS = {
    "top1_triage": (11.26, 3.38),
    "buffering_by_duration": (11.26, 3.38),
    "weekday_weekend_waterfall": (11.26, 3.91),
    "q4_autoplay_reliance": (8.33, 4.33),
    "q1_referrer_location": TALL,
    "q1_titles": TALL,
    "q1_categories": HALF,
    "q4_share_plays_watchers_hours": HALF,
    "q4_intensity": FULL,
    "q4_primary_loyal_overlap": FULL,  # legacy 3-panel; prefer the three _a/_b/_c figures below
    "q4_primary_loyal_overlap_a": HALF,
    "q4_primary_loyal_overlap_b": HALF,
    "q4_primary_loyal_overlap_c": HALF,
    "q4_daily": FULL,
    "q4_hourly": FULL,
    "q4_robustness": HALF,
    "q4_login": FULL,
    "q4_content_mix": HALF,
}


def label(s):
    """Raw platform/referrer string -> display label; unknown strings pass through unchanged."""
    key = _VERSION.sub("", str(s).strip().lower())
    return LABELS.get(key, s)


def focal_colors(categories, focal):
    """ACCENT for the focal category (raw or display name) only, SLATE for everything else."""
    f = label(focal)
    return [ACCENT if label(c) == f else SLATE for c in categories]


def apply_style() -> None:
    """Set the shared matplotlib rcParams (fonts, colours, no grid or top/right spines)."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.dpi": DPI,
            "figure.dpi": 100,
            "figure.constrained_layout.use": True,
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
            "font.size": FONT,
            "axes.labelsize": FONT,
            "xtick.labelsize": FONT,
            "ytick.labelsize": FONT,
            "legend.fontsize": FONT,
            "axes.titlesize": FONT,
            "text.color": TEXT,
            "axes.labelcolor": TEXT,
            "xtick.color": TEXT,
            "ytick.color": TEXT,
            "axes.edgecolor": SLATE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
            "legend.frameon": False,
        }
    )


def new_fig(name, **kw):
    """Styled figure sized exactly to the named slot in SLOTS."""
    apply_style()
    return plt.subplots(figsize=SLOTS[name], **kw)


def bar_labels(ax, bars, fmt="{:,.0f}", horizontal=False, color=TEXT):
    """Direct value labels at the outer end of each bar; horizontal=True for barh."""
    for b in bars:
        w, h = b.get_width(), b.get_height()
        if horizontal:  # right edge also works for waterfall bars drawn with left=
            ax.annotate(
                fmt.format(w),
                (max(b.get_x(), b.get_x() + w), b.get_y() + h / 2),
                xytext=(H_LABEL_OFFSET_PT, 0),
                textcoords="offset points",
                va="center",
                ha="left",
                fontsize=FONT,
                color=color,
            )
        else:
            ax.annotate(
                fmt.format(h),
                (b.get_x() + w / 2, b.get_y() + h),
                xytext=(0, V_LABEL_OFFSET_PT),
                textcoords="offset points",
                va="bottom",
                ha="center",
                fontsize=FONT,
                color=color,
            )


def top_n_tail(series, n=10, other_label="All other referrers"):
    """Top-n of a count series plus the grouped tail: returns (top, tail_n, tail_sum, note).
    The tail is a footnote (note), never a tiny bar."""
    s = series.sort_values(ascending=False)
    top, tail = s.iloc[:n], s.iloc[n:]
    note = (
        f"{other_label} (n={len(tail):,}): {tail.sum():,.0f} plays, {tail.sum() / s.sum():.1%} of total"
        if len(tail)
        else ""
    )
    return top, len(tail), tail.sum(), note


def note(fig, text):
    """Small footnote under the chart (e.g. the grouped tail)."""
    fig.text(0.01, 0.01, text, fontsize=FONT - 1, color=SLATE, ha="left", va="bottom")


def save(fig, name, out_dir=FIG_DIR):
    """Save at the slot's exact pixel size and close the figure; returns the PNG path."""
    w, h = SLOTS[name]
    assert tuple(round(v, 2) for v in fig.get_size_inches()) == (w, h), f"{name}: figsize must equal slot {(w, h)}"
    path = Path(out_dir) / f"{name}.png"
    fig.savefig(path, dpi=DPI, facecolor="white")  # no bbox_inches="tight": keeps the exact slot size
    plt.close(fig)
    return path


if __name__ == "__main__":
    import tempfile

    import pandas as pd
    from PIL import Image

    assert label("tv-android-0.0") == "Android TV" and label("APP-IOS-0.0") == "iOS App"
    assert label("web-mobile") == "Mobile Web" and label("empty") == "No referrer / direct"
    assert label("tv-webos-1.2.3") == "LG TV (webOS)" and label("Netflix") == "Netflix"
    assert focal_colors(["app-android-0.0", "web-mobile"], "Android App") == [ACCENT, SLATE]
    top, k, tot, txt = top_n_tail(pd.Series(range(1, 16), index=list("abcdefghijklmno")), n=10)
    assert len(top) == 10 and k == 5 and tot == 15 and "n=5" in txt and top.iloc[0] == 15
    fig, ax = new_fig("q4_autoplay_reliance")
    bars = ax.barh(["a", "b"], [3, 5])
    bar_labels(ax, bars, horizontal=True)
    with tempfile.TemporaryDirectory() as d:
        w, h = SLOTS["q4_autoplay_reliance"]
        assert Image.open(save(fig, "q4_autoplay_reliance", d)).size == (round(w * DPI), round(h * DPI))
    print("chart_style self-check OK")
