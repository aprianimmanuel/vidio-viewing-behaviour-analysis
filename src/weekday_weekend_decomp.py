"""Weekday vs weekend decomposition of daily plays and watch hours. Run from the project root."""

from itertools import combinations
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

import chart_style as cs

RAW = "read_parquet('data/parquet/*/*.parquet', hive_partitioning=true)"
DIMS = ["location", "platform", "content_type", "referrer_group"]

con = duckdb.connect()
con.execute("SET memory_limit='5GB'; SET threads=4")
# shortcut: splits on ";", so the .sql file must not contain ";" inside comments or strings.
for stmt in Path("src/weekday_weekend_decomp.sql").read_text().replace("{RAW}", RAW).split(";"):
    if stmt.strip():
        con.execute(stmt)

seg = con.sql("SELECT * FROM seg").df()
daily = con.sql("SELECT * FROM daily").df()

wide = seg.pivot(index=["dim", "seg"], columns="daytype")
wide.columns = [f"{m}_{d}" for m, d in wide.columns]
wide = wide.reset_index()
wide["d_plays"] = wide.plays_day_weekend - wide.plays_day_weekday
wide["d_hours"] = wide.hours_day_weekend - wide.hours_day_weekday
wide["d_min"] = wide.min_per_play_weekend - wide.min_per_play_weekday
wide["d_median_sec"] = wide.median_sec_weekend - wide.median_sec_weekday
wide["d_zero_pp"] = (wide.zero_rate_weekend - wide.zero_rate_weekday) * 100
# hours delta = volume effect (plays change at weekday minutes/play)
# + rate effect (minutes/play change at weekend plays)
wide["hours_volume_effect"] = wide.d_plays * wide.min_per_play_weekday / 60
wide["hours_rate_effect"] = wide.plays_day_weekend * wide.d_min / 60

tot = wide[wide.dim == "total"].iloc[0]
body = wide[wide.dim.isin(DIMS + ["news_embed_x_content"])].copy()
body["share_play_delta_pct"] = body.d_plays / tot.d_plays * 100
body["share_hours_delta_pct"] = body.d_hours / tot.d_hours * 100

# Self-checks: shares and the volume/rate split must add up per dimension.
for dim, g in body.groupby("dim"):
    assert abs(g.share_play_delta_pct.sum() - 100) < 1e-6, dim
    assert abs(g.share_hours_delta_pct.sum() - 100) < 1e-6, dim
    assert abs((g.hours_volume_effect + g.hours_rate_effect).sum() - tot.d_hours) < 1e-6, dim

cols = [
    "dim",
    "seg",
    "plays_day_weekday",
    "plays_day_weekend",
    "d_plays",
    "share_play_delta_pct",
    "hours_day_weekday",
    "hours_day_weekend",
    "d_hours",
    "share_hours_delta_pct",
    "hours_volume_effect",
    "hours_rate_effect",
    "min_per_play_weekday",
    "min_per_play_weekend",
    "median_sec_weekday",
    "median_sec_weekend",
    "zero_rate_weekday",
    "zero_rate_weekend",
]
body[cols].to_csv("reports/weekday_weekend_contribution.csv", index=False, float_format="%.4f")
daily.to_csv("reports/weekday_weekend_daily.csv", index=False, float_format="%.2f")

# Reconciliation against the quoted figures (flag > 0.5%).
rec = []
for name, got, want in [
    ("weekday plays/day", tot.plays_day_weekday, 1.60e6),
    ("weekend plays/day", tot.plays_day_weekend, 1.51e6),
    ("weekday hours/day", tot.hours_day_weekday, 184e3),
    ("weekend hours/day", tot.hours_day_weekend, 184e3),
]:
    gap = (got / want - 1) * 100
    rec.append(f"{name}: {got:,.0f} vs {want:,.0f} ({gap:+.2f}%){' MISMATCH >0.5%' if abs(gap) > 0.5 else ''}")
print("\n".join(rec))
print(
    f"plays delta {tot.d_plays/tot.plays_day_weekday*100:+.2f}%, hours delta {tot.d_hours/tot.hours_day_weekday*100:+.2f}%"
)
print(f"total cleaned plays {int(daily.plays.sum()):,}")
Path("reports/weekday_weekend_reconciliation.txt").write_text("\n".join(rec) + "\n")
pd.set_option("display.width", 250)
pd.set_option("display.float_format", "{:,.2f}".format)
print(
    body[
        ["dim", "seg", "d_plays", "share_play_delta_pct", "d_hours", "share_hours_delta_pct", "d_min", "d_zero_pp"]
    ].to_string()
)
print(daily.to_string())

# Exact permutation test over day labels: all C(15,5)=3003 ways to pick 5 weekend days, two-sided,
# so no seed is needed and reruns are identical.
d = daily.assign(other_plays=daily.plays - daily.news_embed_plays)
perm = ["metric,weekday_mean,weekend_mean,diff,p_two_sided"]
for col in ["plays", "news_embed_plays", "other_plays", "hrs"]:
    x = d[col].to_numpy()
    we = (d.daytype == "weekend").to_numpy()
    obs = x[we].mean() - x[~we].mean()
    diffs = np.array([x[list(c)].mean() - np.delete(x, list(c)).mean() for c in combinations(range(len(x)), we.sum())])
    p = (np.abs(diffs) >= abs(obs) - 1e-9).mean()
    perm.append(f"{col},{x[~we].mean():.1f},{x[we].mean():.1f},{obs:.1f},{p:.3f}")
Path("reports/weekday_weekend_permutation.csv").write_text("\n".join(perm) + "\n")
print("\n".join(perm))

# One chart: waterfall of the daily-plays delta by the joint news-embed x content cut (additive, sums to the total).
# Red = the finding (largest drop); the Canva headline carries the title.
g = body[body.dim == "news_embed_x_content"].sort_values("d_plays")
vals = g.d_plays.to_numpy() / 1e3
left = vals.cumsum() - vals
fig, ax = cs.new_fig("weekday_weekend_waterfall")
bars = ax.barh(
    [s.capitalize() for s in g.seg], vals, left=left, color=[cs.ACCENT if v == vals.min() else cs.SLATE for v in vals]
)
cs.bar_labels(ax, bars, "{:+,.0f}k", horizontal=True)
ax.axvline(vals.sum(), color=cs.TEXT, ls="--", lw=1)
ax.set_ylim(-0.6, len(vals) + 0.2)
ax.text(vals.sum(), len(vals) - 0.5, f"  Total {vals.sum():+,.0f}k", ha="left", va="bottom", fontsize=cs.FONT)
ends = np.concatenate([left, left + vals])
ax.set_xlim(ends.min() * 1.08, ends.max() + 0.18 * np.ptp(ends))
ax.set_xlabel("Plays per day, weekend minus weekday (thousands)")
cs.save(fig, "weekday_weekend_waterfall")

# Markdown contribution table (no tabulate dependency).
lines = [
    "| dimension | segment | plays/day wkday | plays/day wkend | delta | share of play delta | hrs/day wkday | hrs/day wkend | delta | share of hours delta | min/play wkday | min/play wkend | median s wkday | median s wkend | zero-dur % wkday | zero-dur % wkend |",
    "|" + "---|" * 16,
]
for r in body.itertuples():
    lines.append(
        f"| {r.dim} | {r.seg} | {r.plays_day_weekday:,.0f} | {r.plays_day_weekend:,.0f} | {r.d_plays:+,.0f} | {r.share_play_delta_pct:+.1f}% "
        f"| {r.hours_day_weekday:,.0f} | {r.hours_day_weekend:,.0f} | {r.d_hours:+,.0f} | {r.share_hours_delta_pct:+.1f}% "
        f"| {r.min_per_play_weekday:.1f} | {r.min_per_play_weekend:.1f} | {r.median_sec_weekday:.0f} | {r.median_sec_weekend:.0f} "
        f"| {r.zero_rate_weekday*100:.1f} | {r.zero_rate_weekend*100:.1f} |"
    )
Path("reports/weekday_weekend_contribution.md").write_text(
    f"Weekend minus weekday, daily averages over 10 weekdays and 5 weekend days (WIB, 2-16 Feb 2020). "
    f"Total delta: {tot.d_plays:+,.0f} plays/day, {tot.d_hours:+,.0f} hours/day. Shares are segment delta / total delta, "
    f"so each dimension sums to 100%; a share above 100% means the segment fell more than the total and others offset it.\n\n"
    + "\n".join(lines)
    + "\n"
)
