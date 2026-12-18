"""Add the Business Opportunity Summary slide (new slide 15, before the closing next-steps slide) to vidio_aprian_question_2.pptx
and re-export the PDF. Numbers are read from vidio_aprian_opportunity_sizing.xlsx (Summary). Run from project root.
shortcut: clones slide 14 by shape name, so rerunning on the edited deck adds a second slide; restore the backup first.
"""

import copy
import subprocess

import openpyxl
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

P = "vidio_aprian_question_2.pptx"
rows = list(
    openpyxl.load_workbook("vidio_aprian_opportunity_sizing.xlsx", data_only=True)["Summary"].iter_rows(
        min_row=5, max_row=7, values_only=True
    )
)
assert [r[0][:2] for r in rows] == ["1.", "2.", "3."]

LEVERS = [  # lever label, key assumption, key risk (assumptions per the xlsx Assumptions tab)
    (
        "Direct web-mobile to app-android",
        "2 / 5 / 10% of 911k direct watchers move, realising 25 / 37.5 / 50% of the gap (1.45 vs 0.40 h per watcher)",
        "Self-selection: movers are likely already heavier; association, not causal",
    ),
    (
        "Emtek embed quality",
        "9.7M plays (27% at 0 s, 1% reach 3+ min); 1 / 3 / 5% of the rest shift to 3+ min at 25 / 50 / 75% realisation",
        "Embeds may be auto-started; shift and realisation are assumed",
    ),
    (
        "Smart TV growth (tv-android, tv-tizen)",
        "Active TV watchers +10 / 25 / 50%; new viewers watch 50% of today's 5.3 / 3.3 h. tv-webos not sized (tracking broken)",
        "New viewers lighter than the heavy tail; not a lower bound",
    ),
]
HEAD = [
    "Lever",
    "Key assumption",
    "Low hrs/day",
    "Base hrs/day",
    "High hrs/day",
    "Base per year (% of hours)",
    "Key risk",
]
WIDTHS = [2500000, 4500000, 1150000, 1150000, 1150000, 1600000, 3951280]  # sums to the 16,001,280 content width
INK, MUTED, RED, PANEL = RGBColor(22, 19, 24), RGBColor(92, 86, 99), RGBColor(229, 23, 63), RGBColor(247, 245, 248)

prs = Presentation(P)


def shape(s, n):
    return next(x for x in s.shapes if x.name == n)


assert len(prs.slides) == 15 and prs.slides[14].shapes[0].text_frame.text.startswith("Five Next Steps")

src = prs.slides[13]
new = prs.slides.add_slide(src.slide_layout)
for el in list(new.shapes._spTree)[2:]:
    new.shapes._spTree.remove(el)
for sh in src.shapes:
    if sh.name in ("TextBox 2", "Group 3", "TextBox 6", "TextBox 13"):  # title, caveat card, footnote
        new.shapes._spTree.append(copy.deepcopy(sh._element))


def set_text(sh, t):
    ps = sh.text_frame.paragraphs
    ps[0].runs[0].text = t
    for r in ps[0].runs[1:]:
        r._r.getparent().remove(r._r)
    for p in ps[1:]:
        p._p.getparent().remove(p._p)


set_text(
    shape(new, "TextBox 2"),
    "Sizeable but Conservative Levers: Smart TV Is Largest, Each Adds Under 2.1% of Watch Hours",
)

nrows = len(rows) + 1
gf = new.shapes.add_table(nrows, len(HEAD), Emu(1143000), Emu(2250000), Emu(sum(WIDTHS)), Emu(4300000))
tbl = gf.table
for i, w in enumerate(WIDTHS):
    tbl.columns[i].width = Emu(w)
tbl.rows[0].height = Emu(750000)
for r in range(1, nrows):
    tbl.rows[r].height = Emu(1150000)


def cell(r, c, text, bold=False, color=INK, fill=None, right=False):
    ce = tbl.cell(r, c)
    ce.fill.solid()
    ce.fill.fore_color.rgb = fill or RGBColor(255, 255, 255)
    p = ce.text_frame.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.size, run.font.bold, run.font.color.rgb = Pt(17), bold, color
    run.font.name = "Inter Bold" if bold else "Inter"
    if right:
        p.alignment = 3  # PP_ALIGN.RIGHT
    ce.margin_left = ce.margin_right = Emu(100000)


for c, h in enumerate(HEAD):
    cell(0, c, h, bold=True, color=RGBColor(255, 255, 255), fill=INK, right=2 <= c <= 5)
for r, (row, (name, assume, risk)) in enumerate(zip(rows, LEVERS, strict=False), 1):
    fill = PANEL if r % 2 == 0 else None
    cell(r, 0, name, bold=True, color=RED, fill=fill)
    cell(r, 1, assume, fill=fill)
    for c, v in zip((2, 3, 4), row[2:5], strict=False):
        cell(r, c, f"{v:,.0f}", bold=c == 3, fill=fill, right=True)
    cell(r, 5, f"{row[5] / 1e6:.2f}M ({row[6]:.2%})", fill=fill, right=True)
    cell(r, 6, risk, color=MUTED, fill=fill)

card, txt = shape(new, "Group 3"), shape(new, "TextBox 6")
card.top, card.height = Emu(6900000), Emu(1250000)
txt.top, txt.height = Emu(7050000), Emu(950000)
set_text(
    txt,
    "Lever 1 falls to ~245 hrs/day Base if only web-mobile watchers active on 2+ days count. Lever 3 is not a lower bound "
    "(the ex-top-1% cross-check is about half). Realisation and shift shares are assumptions, not measured. Levers overlap and are not additive.",
)
foot = shape(new, "TextBox 13")
foot.left, foot.top, foot.width, foot.height = Emu(1143000), Emu(8450000), Emu(16001280), Emu(800000)
set_text(
    foot,
    "Illustrative orders of magnitude: assumes uniform 30% sampling, ignores seasonality / COVID-era shifts (Feb 2020). "
    "15 full WIB days, Feb 2-16. Hours per day at 100% traffic; yearly = per day x 365.",
)

ids = prs.slides._sldIdLst  # move new slide (last) before the closing slide
el = ids[-1]
ids.remove(el)
ids.insert(14, el)
prs.save(P)
subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", ".", P], check=True)
