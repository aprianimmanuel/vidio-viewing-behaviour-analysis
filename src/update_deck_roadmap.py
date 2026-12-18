"""Replace the closing 5-item checklist (slide 16) of vidio_aprian_question_2.pptx with two roadmap slides
(Track A table; Track B table + Week 1 close) and re-export the PDF. Run from project root.
shortcut: expects the 16-slide deck with the checklist last; rerunning on the edited deck fails the assert, restore the backup first.
"""

import copy
import subprocess

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

P = "vidio_aprian_question_2.pptx"
HEAD = ["Initiative", "Horizon", "Owner", "Impact", "Effort", "Primary KPI", "Guardrail metric"]
WIDTHS = [3700000, 1450000, 1500000, 1050000, 1050000, 3750000, 3501280]  # sums to the 16,001,280 content width
A = [
    (
        "A1 Confirm timezone (UTC vs WIB); reconcile play_duration vs end_time - play_time",
        "Days 1-7",
        "Data Eng",
        "H",
        "L",
        "% of plays where the two durations agree",
        "No unannounced restatement of published numbers",
    ),
    (
        "A2 Dual-metric BI standard: split Direct vs Embedded; Plays + Watch Hours + Qualified Plays (>60s) on every dashboard",
        "Days 7-30",
        "Data Eng + Analytics",
        "H",
        "M",
        "% of exec dashboards with all three metrics and the split",
        "Dashboard load time; report adoption",
    ),
    (
        "A3 Fix tv-webos tracking (99.8% zero-duration); audit app-ios duration",
        "Days 1-30",
        "Data Eng + Product",
        "M",
        "M",
        "tv-webos zero-duration share (from 99.8%); iOS audit closed",
        "App crash rate; event volume vs baseline",
    ),
    (
        "A4 Top-1% anomaly rules and bot quarantine pipeline",
        "Days 14-30",
        "Data Eng",
        "M",
        "M",
        "% of implausible top-1% volume flagged and quarantined",
        "False positives: real viewers wrongly flagged",
    ),
]
B = [
    (
        "B1 A/B test, Direct web-mobile: smart-banner / episode-continuation prompt to app-android",
        "Days 30-60",
        "Product",
        "H",
        "M",
        "Qualified plays per user; web-to-app conversion",
        "Page bounce; app uninstall rate",
    ),
    (
        "B2 Emtek embed pilot (kapanlagi, merdeka, liputan6, dream): click-to-play vs auto-start; KPI becomes qualified plays (>1 min) / watch minutes",
        "Days 30-75",
        "Growth + Content",
        "H",
        "M",
        "Qualified plays and watch minutes per 1,000 embed impressions",
        "Partner page engagement; ad revenue per embed",
    ),
    (
        "B3 Autoplay tuning, app-android: does less aggressive autoplay trade low-value inertia for retention?",
        "Days 45-90",
        "Product",
        "M",
        "M",
        "7-day retention; satisfaction score",
        "Total watch hours; ad revenue; churn",
    ),
    (
        "B4 Smart TV growth sizing (tv-android, tv-tizen) for Live TV prime-time households",
        "Days 60-90",
        "Growth + Content",
        "M",
        "L",
        "Sized prime-time household reach and watch-hour upside",
        "Sized only on tracking-clean TV data (needs A3)",
    ),
]
INK, MUTED, RED, PANEL, WHITE = (
    RGBColor(22, 19, 24),
    RGBColor(92, 86, 99),
    RGBColor(229, 23, 63),
    RGBColor(247, 245, 248),
    RGBColor(255, 255, 255),
)

prs = Presentation(P)


def shape(s, n):
    return next(x for x in s.shapes if x.name == n)


assert len(prs.slides) == 16 and prs.slides[15].shapes[0].text_frame.text.startswith("Five Next Steps")
src = prs.slides[13]  # caveat-card slide, same donor as update_deck_opportunity.py


def set_text(sh, t):
    ps = sh.text_frame.paragraphs
    ps[0].runs[0].text = t
    for r in ps[0].runs[1:]:
        r._r.getparent().remove(r._r)
    for p in ps[1:]:
        p._p.getparent().remove(p._p)


def make(title, rows, note, tbl_h, card_top, card_h):
    s = prs.slides.add_slide(src.slide_layout)
    for el in list(s.shapes._spTree)[2:]:
        s.shapes._spTree.remove(el)
    for sh in src.shapes:
        if sh.name in ("TextBox 2", "Group 3", "TextBox 6"):  # title, card, card text
            s.shapes._spTree.append(copy.deepcopy(sh._element))
    set_text(shape(s, "TextBox 2"), title)
    n = len(rows) + 1
    tbl = s.shapes.add_table(n, len(HEAD), Emu(1143000), Emu(2250000), Emu(sum(WIDTHS)), Emu(tbl_h)).table
    for i, w in enumerate(WIDTHS):
        tbl.columns[i].width = Emu(w)
    tbl.rows[0].height = Emu(550000)
    for r in range(1, n):
        tbl.rows[r].height = Emu((tbl_h - 550000) // len(rows))

    def cell(r, c, text, bold=False, color=INK, fill=None, center=False):
        ce = tbl.cell(r, c)
        ce.fill.solid()
        ce.fill.fore_color.rgb = fill or WHITE
        p = ce.text_frame.paragraphs[0]
        run = p.add_run()
        run.text = text
        run.font.size, run.font.bold, run.font.color.rgb = Pt(15), bold, color
        run.font.name = "Inter Bold" if bold else "Inter"
        if center:
            p.alignment = 2  # PP_ALIGN.CENTER
        ce.margin_left = ce.margin_right = Emu(90000)

    for c, h in enumerate(HEAD):
        cell(0, c, h, bold=True, color=WHITE, fill=INK, center=c in (3, 4))
    for r, row in enumerate(rows, 1):
        fill = PANEL if r % 2 == 0 else None
        for c, v in enumerate(row):
            cell(
                r,
                c,
                v,
                bold=c in (0, 3, 4),
                color=RED if c == 0 else MUTED if c == 6 else INK,
                fill=fill,
                center=c in (3, 4),
            )
    card, txt = shape(s, "Group 3"), shape(s, "TextBox 6")
    card.top, card.height = Emu(card_top), Emu(card_h)
    txt.top, txt.height = Emu(card_top + 150000), Emu(card_h - 300000)
    set_text(txt, note)
    return s


make(
    "Track A, Days 1-30: Trust the Numbers Before Acting on Them",
    A,
    "Gate: Track B readouts and the TV sizing start only once A1 (timezone, duration spec) and A3 (tv-webos tracking) are closed. "
    "Impact and Effort are proposed ratings (H/M/L), not measured; no target values are set until baselines exist.",
    5000000,
    7550000,
    1250000,
)
close = make(
    "Track B, Days 30-90: Grow Engaged Viewing",
    B,
    "Week 1 move: A1, confirm the timezone and reconcile play_duration against end_time - play_time. It is low effort, "
    "Data Eng can close it in days, and every KPI above (qualified plays, A/B baselines, TV sizing) depends on it. "
    "Until it is done, no experiment readout can be trusted.",
    5000000,
    7800000,
    1650000,
)
old = prs.slides[15]
ids = prs.slides._sldIdLst
rid = ids[15].rId
prs.part.drop_rel(rid)
ids.remove(ids[15])  # drop the checklist slide; the two new slides now sit at positions 16 and 17
prs.save(P)
subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", ".", P], check=True)
