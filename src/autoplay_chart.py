"""Bar: autoplay share of watch hours per platform. Reads reports/autoplay/matrix.csv."""

import pandas as pd

import chart_style as cs

m = pd.read_csv("reports/autoplay/matrix.csv")
order = [
    "app-android",
    "web-mobile",
    "tv-android",
    "web-desktop",
    "tv-tizen",
    "app-ios",
]  # tv-webos has no usable duration
p = m.pivot(index="platform", columns="start_type", values="hrs").fillna(0).loc[order]
share = (100 * p["autoplay"] / p.sum(axis=1)).sort_values()  # ascending so the largest is on top of a barh
fig, ax = cs.new_fig("q4_autoplay_reliance")
bars = ax.barh([cs.label(i) for i in share.index], share.values, color=cs.focal_colors(share.index, "app-android"))
cs.bar_labels(ax, bars, "{:.0f}%", horizontal=True)
ax.set_xlim(0, share.max() * 1.15)
ax.set_xlabel("Autoplay share of watch hours (%)")
cs.save(fig, "q4_autoplay_reliance")
