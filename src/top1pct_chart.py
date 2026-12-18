"""Chart for the top-1% triage slide. Run from project root after top1pct_triage.py."""

import pandas as pd

import chart_style as cs

seg = pd.read_csv("reports/top1pct/segmentation.csv")
names = {
    "a_clean_engaged": "Clean high-engagement",
    "b_live_tv_box": "TV boxes",
    "d_web_anonymous": "Web-anonymous",
    "c_anomalous": "Anomalous",
}
cols = {
    "a_clean_engaged": "#475569",
    "b_live_tv_box": cs.SLATE,
    "d_web_anonymous": cs.LIGHT,
    "c_anomalous": cs.ACCENT,
}  # red = the finding
order = ["a_clean_engaged", "b_live_tv_box", "d_web_anonymous", "c_anomalous"]
seg = seg.set_index("bucket").loc[order]
seg["pct_top1_watchers"] = 100 * seg.watchers / seg.watchers.sum()  # csv is rounded to 2 dp, 18.65 would print 18.6
fig, a = cs.new_fig("top1_triage")
left = [0, 0]
for k in order:
    v = [seg.loc[k, "pct_top1_watchers"], seg.loc[k, "pct_top1_hrs"]]
    a.barh(["Watcher IDs", "Watch hours"], v, left=left, color=cols[k], label=names[k], height=0.6)
    for i, (x, w) in enumerate(zip(left, v, strict=False)):
        if k == "c_anomalous":  # too thin to hold text: label to the right of the bar end
            a.text(100.8, i, f"{w:.1f}%", va="center", color=cs.ACCENT, fontsize=cs.FONT, fontweight="bold")
        elif w > 8:
            a.text(
                x + w / 2,
                i,
                f"{w:.1f}%",
                ha="center",
                va="center",
                color="white" if k != "d_web_anonymous" else cs.TEXT,
                fontsize=cs.FONT,
            )
    left = [left_i + w for left_i, w in zip(left, v, strict=False)]
a.set_xlim(0, 108)
a.set_xticks([])
a.spines[["bottom", "left"]].set_visible(False)
a.tick_params(left=False)
a.legend(loc="upper center", bbox_to_anchor=(0.5, 1.28), ncol=4, columnspacing=1.0, handlelength=1, handletextpad=0.4)
cs.save(fig, "top1_triage")
