"""Update vidio_aprian_question_2.pptx with the confounding audit (slides 9, 10 edited, new slide 11). Run from the project root.
Backup of the previous deck: cache/render/orig.pptx. shortcut: edits match slide text by shape name, so rerunning on the edited deck fails loudly.
"""

import copy

from pptx import Presentation
from pptx.util import Emu

P = "vidio_aprian_question_2.pptx"
prs = Presentation(P)


def shape(slide, name):
    return next(s for s in slide.shapes if s.name == name)


def set_text(sh, *paras):
    """Replace paragraph texts keeping the first run's formatting of each paragraph; drop surplus paragraphs."""
    ps = sh.text_frame.paragraphs
    assert len(paras) <= len(ps), (sh.name, len(paras), len(ps))
    for p, t in zip(ps, paras, strict=False):
        p.runs[0].text = t
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    for p in ps[len(paras) :]:
        p._p.getparent().remove(p._p)


s9, s10 = prs.slides[8], prs.slides[9]
assert shape(s9, "TextBox 19").text_frame.text == "3×"
set_text(shape(s9, "TextBox 19"), "3× → 1×")
set_text(
    shape(s9, "TextBox 20"),
    "login gap (14.5 vs. 4.9 min) falls to about 1× within the same platform, embed and content type. "
    "76.8% of plays carry an ad. Associations, not causes.",
)
assert shape(s10, "TextBox 16").text_frame.text == "Likely reverse causation"
set_text(shape(s10, "TextBox 16"), "Reverse causation, checked")
set_text(
    shape(s10, "TextBox 17"),
    "Longer plays buffer more and finish more often. At the same duration the gap is about 0 pts, "
    "and slightly negative (-0.5 pts) once watcher effects are added.",
)

# ---- new slide 11: clone slide 7's layout (title, two cards, dark card), swap in our text and chart ----
src = prs.slides[6]
new = prs.slides.add_slide(src.slide_layout)
for el in list(new.shapes._spTree)[2:]:  # drop placeholders, keep the group/non-visual header elements
    new.shapes._spTree.remove(el)
for sh in src.shapes:
    if sh.shape_type != 13:  # skip the picture: needs its own image part
        new.shapes._spTree.append(copy.deepcopy(sh._element))
set_text(shape(new, "TextBox 2"), "Login and Buffering Gaps Shrink Once Platform Mix and Duration Are Controlled")
set_text(shape(new, "TextBox 6"), "Login")
set_text(shape(new, "TextBox 7"), "3× → 1×")
set_text(
    shape(new, "TextBox 8"),
    "mean minutes a play, logged in vs. not. Same platform, embed and content type, plus hour and date: "
    "about 0 min (95% CI -2.1 to +1.2). Each watcher counted once: +1.5 min.",
)
set_text(shape(new, "TextBox 12"), "Buffering")
set_text(shape(new, "TextBox 13"), "-0.5 pts")
set_text(
    shape(new, "TextBox 14"),
    "completion gap for buffered plays, against +6.1 pts raw. Controls: duration bins, platform, hour, date "
    "and watcher effect. VOD with duration above zero: -2.1 pts.",
)
set_text(shape(new, "TextBox 18"), "Ads, and what the models cannot settle")
dark = shape(new, "TextBox 20")
set_text(
    dark,
    "Ads: no duration gap within the same strata, but ad plays are 2.7 pts more often zero-duration, "
    "and last 0.3 min less for the same watcher.",
    "Login cannot take a watcher effect: no watcher is both logged in and logged out.",
    "Duration is partly an outcome of buffering, so these are associations, not causal effects.",
)
for p in dark.text_frame.paragraphs:  # 3 bullets fit the card at 18 pt
    for r in p.runs:
        r.font.size = Emu(228600)  # 18 pt
new.shapes.add_picture("figures/buffering_by_duration.png", Emu(1143000), Emu(2900000), width=Emu(10300000))

ids = prs.slides._sldIdLst  # move the new slide (last) to position 11
el = ids[-1]
ids.remove(el)
ids.insert(10, el)
prs.save(P)
