"""Slide 11 chart: share of plays / unique watchers / watch hours by platform, deck style, display labels.
Data: vidio_aprian_question_4.xlsx (scorecard_main). Size matches the slide 11 picture slot (8.33 x 3.74 in)."""

from pathlib import Path

import matplotlib.pyplot as plt
import openpyxl

from chart_style import ACCENT, FIG_DIR, LIGHT, SLATE, TEXT, apply_style, label

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["app-android", "web-mobile", "web-desktop", "tv-android", "app-ios", "tv-tizen", "tv-webos"]
WRAP = {"Samsung TV (Tizen)": "Samsung TV\n(Tizen)", "LG TV (webOS)": "LG TV\n(webOS)"}


def wrap(name):
    return WRAP.get(name) or name.replace(" ", "\n", 1)


rows = list(
    openpyxl.load_workbook(ROOT / "vidio_aprian_question_4.xlsx", data_only=True)["scorecard_main"].iter_rows(
        values_only=True
    )
)
d = {r[0]: r for r in rows[1:]}
tot = [sum(d[p][i] for p in ORDER) for i in (1, 2, 3)]
tot[1] = 10_277_562  # unique watchers overall (a watcher can use >1 platform; shares need not sum to 100)
assert abs(sum(d[p][1] for p in ORDER) - 23_559_900) < 10  # plays reconcile to the cleaned total
apply_style()
fig, ax = plt.subplots(figsize=(8.33, 3.74))
w = 0.27
series = [("Plays", LIGHT, 1), ("Unique watchers", SLATE, 2), ("Watch hours", TEXT, 3)]
for k, (name, col, i) in enumerate(series):
    vals = [100 * d[p][i] / tot[i - 1] for p in ORDER]
    xs = [j + (k - 1) * w for j in range(len(ORDER))]
    cols = [ACCENT if (name == "Watch hours" and p == "app-android") else col for p in ORDER]
    bars = ax.bar(xs, vals, w, color=cols, label=name)
    for b, v in zip(bars, vals, strict=False):
        if v >= 3:
            ax.annotate(
                f"{v:.0f}",
                (b.get_x() + w / 2, v),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=12,
                color=TEXT,
            )
ax.set_xticks(range(len(ORDER)), [wrap(label(p)) for p in ORDER], fontsize=11)
ax.set_ylabel("Share of total (%)", fontsize=12)
ax.set_ylim(0, 92)
from matplotlib.patches import Patch

ax.legend(
    handles=[Patch(color=c, label=n) for n, c, _ in series[:2]] + [Patch(color=TEXT, label="Watch hours")],
    loc="upper right",
    fontsize=12,
)
fig.savefig(FIG_DIR / "q4_share_plays_watchers_hours.png", dpi=300, facecolor="white")
print("ok")
