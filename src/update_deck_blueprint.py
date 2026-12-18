"""Restructure vidio_aprian_question_2.pptx (17 slides) into the executive-first blueprint:
13 main slides + 6 appendix slides. Run from project root.
shortcut: expects the 17-slide deck; rerunning on the edited deck fails the assert, restore the backup first."""

import copy
import subprocess

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

P = "vidio_aprian_question_2.pptx"
INK, MUTED, RED, PANEL, WHITE = (
    RGBColor(22, 19, 24),
    RGBColor(92, 86, 99),
    RGBColor(229, 23, 63),
    RGBColor(247, 245, 248),
    RGBColor(255, 255, 255),
)

prs = Presentation(P)
assert len(prs.slides) == 17 and prs.slides[15].shapes[0].text_frame.text.startswith("Track A")
S = {i: prs.slides[i - 1] for i in range(1, 18)}  # original numbering


def walk(shapes):
    for sh in shapes:
        yield sh
        if sh.shape_type == 6:
            yield from walk(sh.shapes)


def get(slide, name):
    return next(s for s in walk(slide.shapes) if s.name == name)


def drop(slide, *names):
    for n in names:
        el = get(slide, n)._element
        el.getparent().remove(el)


def settext(sh, t, para=0):
    ps = sh.text_frame.paragraphs
    ps[para].runs[0].text = t
    for r in ps[para].runs[1:]:
        r._r.getparent().remove(r._r)


def setparas(sh, texts):
    ps = sh.text_frame.paragraphs
    tpl = ps[0]._p
    for p in ps[1:]:
        p._p.getparent().remove(p._p)
    for _ in texts[1:]:
        tpl.addnext(copy.deepcopy(tpl))  # insert after template; reversed order fixed below
    for p, t in zip(sh.text_frame.paragraphs, texts, strict=False):
        p.runs[0].text = t
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)


def dup(src):
    d = prs.slides.add_slide(src.slide_layout)
    tree = d.shapes._spTree
    for el in list(tree)[2:]:
        tree.remove(el)
    for el in list(src.shapes._spTree)[2:]:
        tree.append(copy.deepcopy(el))
    for rid, rel in src.part.rels.items():
        if rel.reltype.endswith("/image"):
            new = d.part.relate_to(rel.target_part, rel.reltype)
            for b in tree.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
                k = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
                if b.get(k) == rid:
                    b.set(k, new)
    return d


# ---- new slides (donors copied before any edit) ----
LOGIN, BUFF, ROAD = dup(S[12]), dup(S[12]), dup(S[16])

# ---- 3 Executive summary (orig 4)
s = S[4]
settext(get(s, "TextBox 2"), "Android App Drives Half of Watch Time; Fix Tracking First, Then Scale Engaged Viewing")
for lab, val, lt, vt in (
    (
        "TextBox 22",
        "TextBox 23",
        "Timing & mix",
        "Viewing peaks at 21:00 WIB (UTC assumed); livestreams carry 62.4% of watch hours.",
    ),
    (
        "TextBox 25",
        "TextBox 26",
        "Traffic quality",
        "51.1% of plays are embeds with 4.6% of watch time; login and buffering gaps shrink.",
    ),
    (
        "TextBox 28",
        "TextBox 29",
        "Audience & platform",
        "Top 1% hold 48.5% of watch time; app-android leads, with autoplay, cookie-ID and TV caveats.",
    ),
):
    settext(get(s, lab), lt)
    settext(get(s, val), vt)
rec = get(s, "TextBox 32").text_frame.paragraphs[0].runs
rec[1].text = (
    " Track plays and watch time side by side, treat embeds separately, prioritise app-android, and fix tracking first. Tools and reproducibility: Appendix A1."
)

# ---- 4 Data trust (orig 5)
s = S[5]
settext(get(s, "TextBox 2"), "Cleaning Removed 0.18M of 23.74M Plays; Timezone Is the Key Assumption")
p = get(s, "TextBox 4").text_frame.paragraphs
new = copy.deepcopy(p[-1]._p)
p[-1]._p.addnext(new)
p = get(s, "TextBox 4").text_frame.paragraphs
p[-1].runs[
    0
].text = "Key caveats: 16-day window (Feb 2020), 30% sample, cookie-based web IDs, only 8% of watchers log in. Tools and memory limits: Appendix A1."
for r in p[-1].runs[1:]:
    r._r.getparent().remove(r._r)

# ---- 5 Peak: fix forward reference
for sh in walk(S[6].shapes):
    if sh.has_text_frame:
        for pr in sh.text_frame.paragraphs:
            for r in pr.runs:
                if "(next slide)" in r.text:
                    r.text = r.text.replace("(next slide)", "(Appendix A2)")

# ---- 7 Embeds (orig 9): login card becomes the reporting rule; login chart leaves
s = S[9]
LOGIN_CHART = copy.deepcopy(get(s, "Freeform 22")._element)
drop(s, "Freeform 22")
settext(get(s, "TextBox 18"), "Reporting rule")
settext(get(s, "TextBox 19"), "2 views")
settext(
    get(s, "TextBox 20"),
    "Report Direct and Embedded plays and watch hours separately; judge embeds on qualified plays (over 1 min), not raw plays.",
)
f = get(s, "Freeform 21")
f.left = Emu((18288000 - f.width) // 2)

# ---- 8 Login & Ads (new)
s = LOGIN
drop(s, "Group 9", "TextBox 12", "TextBox 13", "TextBox 14", "Picture 317")
settext(get(s, "TextBox 2"), "Login and Ad Gaps Shrink Once Platform Mix Is Controlled")

# ---- 9 Top 1% (orig 10)
s = S[10]
settext(get(s, "TextBox 2"), "Top 1% of Watchers Hold 48.5% of Watch Time, and the Ranking Survives Triage")
settext(get(s, "TextBox 14"), "Triage result")
drop(s, "AutoShape 15", "TextBox 16", "TextBox 18", "Group 19", "TextBox 22", "TextBox 23", "Group 24", "TextBox 27")
t = get(s, "TextBox 17")
t.top, t.height = Emu(3809880), Emu(5200000)
setparas(
    t,
    [
        "Triage of the top 1% (102.8k IDs):",
        "59% clean app viewers, 22% live-TV boxes, 19% web-anonymous (cookie-based).",
        "410 IDs (0.4%) are implausible and hold 7.2% of top-1% hours; one app-android ID has 60k hours.",
        "Without them app-android keeps 49.3% of hours (50.0% before), so the platform ranking holds.",
    ],
)
settext(get(s, "TextBox 10"), "Quarantine the 410 implausible IDs (Track A4) and keep the rest. Detail: Appendix A3.")

# ---- 10 Buffering (new)
s = BUFF
drop(s, "Group 3", "TextBox 6", "TextBox 7", "TextBox 8")
settext(get(s, "TextBox 2"), "Buffering's Raw +6.1-Point Completion Edge Disappears Once Play Duration Is Controlled")
dy = Emu(2666880 - 6346880)
for n in ("Group 9", "TextBox 12", "TextBox 13", "TextBox 14"):
    get(s, n).top += dy
settext(get(s, "TextBox 18"), "Why the raw gap flips: reverse causation")
setparas(
    get(s, "TextBox 20"),
    [
        "Longer plays buffer more and finish more often. At the same duration the gap is about 0 pts, and -0.5 pts with a watcher effect.",
        "Plays with over 30 s of buffering: 1.8% of plays under 1 minute, 44% of plays over 60 minutes.",
        "Duration is partly an outcome of buffering, so these are associations, not causal effects.",
    ],
)

# ---- 11 Q4 platform (orig 13)
s = S[13]
settext(
    get(s, "TextBox 2"), "Android App Leads Watch Time, but Autoplay, Cookie-ID, Login, Window and TV Caveats Apply"
)
settext(get(s, "TextBox 9"), "Caveats that qualify the ranking")
get(s, "TextBox 9").top = Emu(7230000)
drop(s, "TextBox 12", "TextBox 13", "Table 10")
b = get(s, "TextBox 8").text_frame.paragraphs
b[3].runs[
    0
].text = (
    "Holds up: #1 in all 8 variants, also without the 410 anomalous IDs (49.3%) and without autoplay (35.4% vs 23.5%)."
)
for r in b[3].runs[1:]:
    r._r.getparent().remove(r._r)
ROWS = [
    ("Caveat", "What the data shows", "How I handled it"),
    (
        "Autoplay",
        "49% of app-android hours; the flag may reflect the app starting playback",
        "Still #1 without it (35.4% vs 23.5%)",
    ),
    (
        "Cookie-ID",
        "73% of web-mobile watchers have one play, against 33% on app-android",
        "Rank on watch time, not watcher counts",
    ),
    ("Login", "Only 8% of watchers ever log in", "Logged-in view is directional only"),
    ("16-day window", "Feb 2020, two days partial; seasonality cannot be tested", "A snapshot, not a trend"),
    ("tv-tizen", "3.1 hrs per watcher, but only about 22k watchers", "TV follow-up; too small to beat app-android"),
    (
        "tv-android, tv-webos",
        "tv-android 4.9 hrs (~82k watchers); tv-webos 99.8% zero-duration",
        "Fix tracking first (Track A3)",
    ),
]


def table(slide, rows, widths, x, y, hdr_h, row_h, size, bold_cols=(), red_col=0, center_cols=()):
    tbl = slide.shapes.add_table(
        len(rows), len(widths), Emu(x), Emu(y), Emu(sum(widths)), Emu(hdr_h + row_h * (len(rows) - 1))
    ).table
    for i, w in enumerate(widths):
        tbl.columns[i].width = Emu(w)
    tbl.rows[0].height = Emu(hdr_h)
    for r in range(1, len(rows)):
        tbl.rows[r].height = Emu(row_h)
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            ce = tbl.cell(r, c)
            ce.fill.solid()
            ce.fill.fore_color.rgb = INK if r == 0 else PANEL if r % 2 == 0 else WHITE
            para = ce.text_frame.paragraphs[0]
            run = para.add_run()
            run.text = v
            bold = r == 0 or c in bold_cols
            run.font.size, run.font.bold, run.font.name = Pt(size), bold, "Inter Bold" if bold else "Inter"
            run.font.color.rgb = WHITE if r == 0 else RED if c == red_col else MUTED if c == len(row) - 1 else INK
            if c in center_cols:
                para.alignment = 2
            ce.margin_left = ce.margin_right = Emu(90000)
            ce.margin_top = ce.margin_bottom = Emu(30000)
    return tbl


table(s, ROWS, [2900000, 8200000, 4901280], 1143000, 7620000, 340000, 320000, 14, bold_cols=(0,))

# ---- 12 Sizing (orig 15)
settext(
    get(S[15], "TextBox 2") if any(x.name == "TextBox 2" for x in S[15].shapes) else S[15].shapes[0],
    "Smart TV Is the Largest Lever, but Each Lever Adds Under 2.1% of Hours",
)

# ---- 13 Two-track roadmap (new)
s = ROAD
drop(s, "Table 252")
settext(get(s, "TextBox 2"), "Run Two Tracks: Fix the Numbers in 30 Days, Then Grow Engaged Viewing")
settext(
    get(s, "TextBox 6"),
    "Week 1 move: A1, confirm the timezone and reconcile durations; every KPI and A/B baseline depends on it. "
    "Gate: Track B readouts and TV sizing start only after A1 and A3 close. KPIs and guardrails: Appendix A5 and A6.",
)
RM = [
    ("Track A, Days 1-30: trust the numbers", "Owner", "Track B, Days 30-90: grow engaged viewing", "Owner"),
    (
        "A1 Confirm timezone; reconcile play_duration vs end_time",
        "Data Eng",
        "B1 A/B test: web-mobile prompt to app-android",
        "Product",
    ),
    (
        "A2 Dual-metric BI standard: Direct vs Embedded",
        "Data Eng + Analytics",
        "B2 Embed pilot: click-to-play vs auto-start",
        "Growth + Content",
    ),
    (
        "A3 Fix tv-webos tracking; audit app-ios duration",
        "Data Eng + Product",
        "B3 Autoplay tuning on app-android",
        "Product",
    ),
    (
        "A4 Top-1% anomaly rules and bot quarantine",
        "Data Eng",
        "B4 Smart TV growth sizing (needs A3)",
        "Growth + Content",
    ),
]
table(s, RM, [5800000, 2200000, 5800000, 2201280], 1143000, 2250000, 650000, 1000000, 18, bold_cols=(0, 2), red_col=-1)
card, txt = get(s, "Group 3"), get(s, "TextBox 6")
card.top, card.height = Emu(7550000), Emu(1650000)
txt.top, txt.height = Emu(7700000), Emu(1350000)

# ---- appendix titles
for i, pre in ((3, "A1"), (7, "A2"), (11, "A3"), (14, "A4"), (16, "A5"), (17, "A6")):
    t = min((x for x in S[i].shapes if x.has_text_frame and x.text_frame.text.strip()), key=lambda x: x.top)
    old = t.text_frame.paragraphs[0].runs[0].text.removeprefix("Backup: ")
    settext(t, f"{pre} Appendix: {old}")

# ---- login chart: moved from the embeds slide
LOGIN.shapes._spTree.append(LOGIN_CHART)
RK = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
for b in LOGIN_CHART.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
    b.set(
        RK,
        LOGIN.part.relate_to(
            S[9].part.rels[b.get(RK)].target_part,
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
        ),
    )
cs = LOGIN.shapes[-1]
cs.width, cs.height = Emu(9600000), Emu(int(9600000 * 2066040 / 6095160))
cs.left, cs.top = Emu(1143000 + 350000), Emu(2900000)
for n in ("Group 15", "TextBox 18", "TextBox 20"):
    sh = get(LOGIN, n)
    sh.width = Emu(16001280 if n == "Group 15" else 15239160)
setparas(
    get(LOGIN, "TextBox 20"),
    [
        "Raw view: logged-in plays are 22.6% of plays and 46.5% of hours (14.5 vs 4.9 min a play); 76.8% of plays carry an ad.",
        "Ads: no duration gap within the same strata, but ad plays are 2.7 pts more often zero-duration, and last 0.3 min less for the same watcher.",
        "Login cannot take a watcher effect: no watcher is both logged in and logged out. These are associations, not causal effects.",
    ],
)

# ---- final order
order = (
    [S[i] for i in (1, 2, 4, 5, 6, 8, 9)]
    + [LOGIN, S[10], BUFF, S[13], S[15], ROAD]
    + [S[i] for i in (3, 7, 11, 14, 16, 17)]
)
ids = prs.slides._sldIdLst
by = {sl.part: el for sl, el in zip(prs.slides, list(ids), strict=False)}
for el in list(ids):
    ids.remove(el)
for sl in order:
    ids.append(by[sl.part])
assert len(ids) == 19
prs.save(P)
subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", ".", P], check=True)
