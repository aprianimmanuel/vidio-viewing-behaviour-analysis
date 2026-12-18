"""Buffering exposure by play-duration bucket (VOD+catchup). Run src/confounding_audit.py first."""

import pandas as pd

import chart_style as cs

bk = pd.read_csv("reports/confounding/bucket.csv")
lab = [b.split(": ")[1] for b in bk.b]
fig, ax = cs.new_fig("buffering_by_duration")
v = bk.buf30_rate * 100
bars = ax.bar(lab, v, color=[cs.ACCENT if i == v.idxmax() else cs.SLATE for i in v.index])  # longest plays = focal
cs.bar_labels(ax, bars, "{:.0f}%")
ax.set_ylim(0, v.max() * 1.18)
ax.set_ylabel("Plays with >30 s buffering (%)")
ax.set_xlabel("Play duration")
cs.save(fig, "buffering_by_duration")
