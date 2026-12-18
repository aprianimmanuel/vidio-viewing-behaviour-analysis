"""Add the top-1% triage slide (new slide 11) and refresh slides 10, 12, 14 of vidio_aprian_question_2.pptx. Run from project root.
Backup of the previous deck: cache/render/pre_top1.pptx. Afterwards, step 5 on the last slide was re-split into a bold lead plus regular text by hand (see answers.md notes). shortcut: matches shapes by name, so rerunning on the edited deck fails loudly.
"""

import copy

from pptx import Presentation
from pptx.util import Emu

P = "vidio_aprian_question_2.pptx"
prs = Presentation(P)


def shape(s, n):
    return next(x for x in s.shapes if x.name == n)


def set_text(sh, *paras):
    ps = sh.text_frame.paragraphs
    assert len(paras) <= len(ps), (sh.name, len(paras), len(ps))
    for p, t in zip(ps, paras, strict=False):
        p.runs[0].text = t
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    for p in ps[len(paras) :]:
        p._p.getparent().remove(p._p)


s10, s12, s14 = prs.slides[9], prs.slides[11], prs.slides[13]
assert shape(s10, "TextBox 10").text_frame.text.startswith("Audit the top 1%")
set_text(shape(s10, "TextBox 10"), "Audited: 410 of 102.8k IDs are implausible (7.2% of top-1% hours). Next slide.")
t = shape(s12, "TextBox 8").text_frame
assert t.paragraphs[3].runs[0].text.startswith("Holds up")
t.paragraphs[3].runs[0].text = (
    "Holds up: #1 in all 8 filter variants, and with the 410 anomalous top-1% IDs removed (49.3%). "
    "Without autoplay (49% of its hours) Android still leads, 35.4% to 23.5%."
)
n5 = shape(s14, "TextBox 38")
assert n5.text_frame.text.startswith("Inspect top 1%")
set_text(
    n5,
    "Act on the top-1% audit: drop IDs with 3+ simultaneous streams from reporting, and review 118 IDs above 24 h a day with engineering. Evaluate dedicated TV retention.",
)

# new slide: clone the confounding slide (title, two cards, dark card, picture)
src = prs.slides[10]
new = prs.slides.add_slide(src.slide_layout)
for el in list(new.shapes._spTree)[2:]:
    new.shapes._spTree.remove(el)
for sh in src.shapes:
    if sh.shape_type != 13:
        new.shapes._spTree.append(copy.deepcopy(sh._element))
set_text(
    shape(new, "TextBox 2"),
    "410 Implausible IDs Hold 7.2% of Top-1% Hours, and the Platform Ranking Holds Without Them",
)
set_text(shape(new, "TextBox 6"), "Anomalous IDs")
set_text(shape(new, "TextBox 7"), "410 of 102.8k")
set_text(
    shape(new, "TextBox 8"),
    "top-1% IDs (0.4%) are implausible: over 24 h in a day, 16 h a day on average, or 3+ streams at once. "
    "One app-android ID alone has 60k hours (2.2% of all hours).",
)
set_text(shape(new, "TextBox 12"), "Without them")
set_text(shape(new, "TextBox 13"), "49.3%")
set_text(
    shape(new, "TextBox 14"),
    "app-android share of hours, from 50.0%. Top-1% share 46.7% (48.5%). tv-android 4.49 hrs per watcher "
    "(4.84), still the highest.",
)
set_text(shape(new, "TextBox 18"), "What the top 1% is made of")
dark = shape(new, "TextBox 20")
set_text(
    dark,
    "59% of IDs are clean app viewers, 22% live-TV boxes and 19% web-anonymous (cookie-based). 0.4% are anomalous.",
    "118 IDs log over 24 h in a day with no overlapping timestamps: duration and timestamps disagree, a logging issue.",
    "12% loop one live channel. Kept as normal viewing: a favourite channel, not a bot.",
)
for p in dark.text_frame.paragraphs:
    for r in p.runs:
        r.font.size = Emu(228600)
new.shapes.add_picture("figures/top1_triage.png", Emu(1143000), Emu(2900000), width=Emu(10300000))
ids = prs.slides._sldIdLst
el = ids[-1]
ids.remove(el)
ids.insert(10, el)
prs.save(P)
