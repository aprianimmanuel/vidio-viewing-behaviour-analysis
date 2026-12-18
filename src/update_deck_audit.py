"""Pre-submission audit edits to vidio_aprian_question_2.pptx (naming, caveats, footnotes, appendix labels X1-X6). Run from project root.
Backup first. shortcut: matches shapes by id and asserts the old text, so rerunning on the edited deck fails loudly."""

import copy
import re

from pptx import Presentation
from pptx.util import Emu

P = "vidio_aprian_question_2.pptx"
prs = Presentation(P)


def S(n):
    return prs.slides[n - 1]


def shape(n, i):
    return next(x for x in S(n).shapes if x.shape_id == i)


def set_para(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def edit(n, i, j, old, new):
    p = shape(n, i).text_frame.paragraphs[j]
    assert old in p.text, (n, i, j, p.text)
    set_para(p, p.text.replace(old, new))


def put(n, i, j, old_start, new):
    p = shape(n, i).text_frame.paragraphs[j]
    assert p.text.startswith(old_start), (n, i, j, p.text)
    set_para(p, new)


def footnote(n, x, y, w, sz, text):
    src = shape(12, 259)
    el = copy.deepcopy(src._element)
    S(n).shapes._spTree.append(el)
    sh = S(n).shapes[-1]
    sh._element.nvSpPr.cNvPr.set("id", str(max(s.shape_id for s in S(n).shapes) + 1))
    sh._element.nvSpPr.cNvPr.set("name", "Footnote")
    sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(y), Emu(w), Emu(sz * 300)
    p = sh.text_frame.paragraphs[0]
    set_para(p, text)
    p.runs[0].font.size = Emu(sz * 127)  # sz is hundredths of a point
    p._p.pPr.find("{*}lnSpc")[0].set("val", str(round(sz * 1.4)))


# 1 cover, 2 about, 3 summary
put(1, 63, 0, "Data Analyst", "Data Analyst Take-Home Test — Analysis of 23.56M Plays (30% sample, 1–16 Feb 2020)")
put(
    2,
    83,
    0,
    "Data Scientist at",
    "Data Scientist at PT Star Poin Indonesia (Sinar Mas Group). Five years as the only data person on a 150k-member loyalty platform.",
)
put(3, 144, 0, "Viewing peaks", "Peak 21:00 WIB (assuming raw timestamps are UTC); livestreams: 62.4% of watch hours.")
put(
    3,
    147,
    0,
    "51.1%",
    "Embeds: 51.1% of plays, 4.6% of time; login gap shrinks to ~0; buffering gap flips to -0.5 pts.",
)
sh = shape(3, 135)
sh._element.getparent().remove(sh._element)  # duplicate hedge: "Indicative" already says it
# 4 cleaning
put(
    4,
    156,
    1,
    "Excluded",
    "Excluded corrupted logs where end time is before play time (0.5%, 0.52% unrounded) or unrealistically long sessions over 24 hours (47 records).",
)
edit(4, 156, 4, "Appendix A1", "Appendix X1")
put(4, 166, 0, "Raw input", "Raw input: 5 GB gzipped CSV (an estimated 25 to 40 GB uncompressed).")
# 5 time pattern
put(5, 175, 0, "Viewing Peaks", "Viewing Peaks at 21:00 WIB; Weekends Have Fewer, Slightly Longer Plays (Mix Effect)")
put(
    5,
    186,
    0,
    "Weekends have",
    "Weekends have 5.4% fewer plays a day than weekdays (1.512M vs. 1.599M), but the same watch time, "
    "about 184k hours a day (sample, 15 full days). News-site embeds drive the play drop (Appendix X2). p = 0.27, 2 weekends: could be chance.",
)
for i in (184, 185, 186):  # make room: the longer text would overflow the card
    shape(5, i).top -= 550000
# 7 embeds
put(7, 218, 0, "2 views", "Split Direct and Embedded in every report")
r = shape(7, 218).text_frame.paragraphs[0].runs[0]
r.font.size = Emu(24 * 12700)
shape(7, 218).text_frame.paragraphs[0]._p.pPr.find("{*}lnSpc")[0].set("val", "2900")
# 8 / 10 / 11 titles and caveats
put(8, 300, 0, "Login and Ad", "Login Gap Vanishes; Ad Effect Is Small but Persists")
put(
    10,
    312,
    0,
    "completion gap",
    "completion gap for buffered plays (VOD + catchup), against +6.1 pts raw. Controls: duration bins, platform, hour, date and watcher effect. VOD with duration above zero: -2.1 pts.",
)
put(
    10, 317, 1, "Plays with over", "Over 30 s of buffering: 1.8% of plays under 1 minute, 44% of plays over 60 minutes."
)
put(
    10,
    317,
    2,
    "Duration is partly",
    "Sign depends on duration binning (+1.4 / -1.0 pts); duration is partly an outcome of buffering, so these are associations, not causal effects.",
)
put(11, 248, 0, "Android App Leads", "Android App Leads Watch Time, and the Lead Survives Five Caveats")
# 9 / 16 top-1% wording and footnotes
edit(9, 230, 0, "Appendix A3", "Appendix X3")
put(9, 237, 1, "59%", "59.1% clean high-engagement, 21.8% TV boxes, 18.7% web-anonymous (cookie-based).")
put(
    16,
    317,
    0,
    "59%",
    "59.1% of IDs are clean high-engagement, 21.8% TV boxes and 18.7% web-anonymous (cookie-based). 0.4% are anomalous.",
)
RULES = "never logged in with 100% embed (142 IDs), or over 500 plays in a day (1 ID)"
BASE = "Top-1% shares use 2.77M hrs from the triage, 0.76% below the 2.79M cleaned hours; this explains 50.0% vs 49.8% and 4.84 vs 4.9 hrs per watcher."
footnote(
    9,
    10858680,
    6850000,
    5904720,
    1400,
    "Buckets (share of top-1% IDs): (a) clean high-engagement 59.1%, (b) TV boxes 21.8%, (c) anomalous 0.4%, (d) web-anonymous 18.7%. "
    "An ID is anomalous if it trips any rule: over 16 h a day on average, over 24 h in one day, 3+ simultaneous streams, "
    + RULES
    + ". "
    + BASE,
)
footnote(16, 1143000, 9800000, 16001280, 1300, "Anomaly rules also include " + RULES + ". " + BASE)
# 11 / 12 hours-per-watcher footnotes, Emtek definition
footnote(
    11,
    1143000,
    9930000,
    16001280,
    1200,
    "Hours per watcher depend on the population: all watchers 1.41 (Android App) and 4.9 (Android TV, all plays); slide 12 uses non-zero-duration watchers "
    "(direct Android App 1.45 robust / 1.52 raw, Android TV 5.3).",
)
footnote(
    12,
    1143000,
    9280000,
    16001280,
    1950,
    "Emtek-owned news sites (outside knowledge, not in the data). Hours per watcher here count non-zero-duration watchers (direct Android App 1.45 robust, "
    "1.52 raw; Android TV 5.3); slide 11 counts all watchers (Android App 1.41, Android TV 4.9).",
)
# regenerated chart (bucket labels renamed in src/top1pct_chart.py): swap the picture bytes
pic = next(x for x in S(16).shapes if x.shape_type == 13)
S(16).part.related_part(pic._element.blip_rId)._blob = open("figures/top1_triage.png", "rb").read()
# 13 cross-ref
edit(13, 252, 0, "Appendix A5 and A6", "Appendix X5 and X6")
# appendix titles A1-A6 -> X1-X6, and wording sweeps over every run and table cell
SWEEP = [
    (r"^A([1-6]) Appendix:", r"X\1 Appendix:"),
    (r"Appendix A([1-6])", r"Appendix X\1"),
    (r"\bAndroid\b(?! App| TV)", "Android App"),
    (r"Live TV, non-news", "Livestream, non-news"),
    (r"for Live TV prime-time", "for livestream prime-time"),
    (r"mostly live TV", "mostly livestreams"),
    (r"qualified plays \(over 1 min\)", "qualified plays (>1 min)"),
    (r"Qualified Plays \(>60s\)", "Qualified plays (>1 min)"),
]


def runs(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from runs(sh.shapes)
        elif sh.has_text_frame:
            yield from (r for p in sh.text_frame.paragraphs for r in p.runs)
        elif sh.has_table:
            yield from (r for row in sh.table.rows for c in row.cells for p in c.text_frame.paragraphs for r in p.runs)


for s in prs.slides:
    for r in runs(s.shapes):
        t = r.text
        for a, b in SWEEP:
            t = re.sub(a, b, t)
        r.text = t
# the deck carries one orphan slide part (rel without sldId) that collides on save: drop its rel
live = {i.rId for i in prs.slides._sldIdLst}
for rid, rel in list(prs.part.rels.items()):
    if rel.reltype.endswith("/slide") and rid not in live:
        prs.part.drop_rel(rid)
prs.save(P)
