"""Opportunity sizing for 3 levers (Low/Base/High). Run from project root: .venv/bin/python -I src/opportunity_sizing.py
Read-only on cache/top1.duckdb + cache/q1_clean.duckdb. Window = 15 full WIB days (2020-02-02..02-16); Feb 1 (partial) excluded.
Writes vidio_aprian_opportunity_sizing.xlsx (live formulas, recalculated via LibreOffice if present) + reports/opportunity_sizing.md.
All 100%-traffic / annualised numbers are ILLUSTRATIVE orders of magnitude: uniform 30% sampling, no seasonality / COVID-era shifts.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import duckdb
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

D0, D1, DAYS, SAMPLE = "2020-02-02", "2020-02-16", 15, 0.30
OUT_XLSX, OUT_MD = Path("vidio_aprian_opportunity_sizing.xlsx"), Path("reports/opportunity_sizing.md")
REFS = ("kapanlagi", "merdeka", "liputan6", "dream")
ILLUS = "*illustrative orders of magnitude: assumes uniform 30% sampling, ignores seasonality / COVID-era shifts (Feb 2020)*"
SC = ("Low", "Base", "High")

# ---------- 1. observed inputs (only place that touches data) ----------
c = duckdb.connect("cache/top1.duckdb", read_only=True)
W = f"dt BETWEEN '{D0}' AND '{D1}'"


def one(sql):
    return c.execute(sql).fetchone()


tot_hrs = one(f"select sum(dur)/3600 from clean where {W}")[0]
app_hrs_all = one(f"select sum(dur)/3600 from clean where {W} and platform='app-android'")[0]
wm = one(
    f"""with w as (select wid, sum(dur)/3600 h, count(distinct dt) d from clean where {W} and platform='web-mobile' and not embed and dur>0 group by 1)
 select count(*), sum(h), count(*) filter (d>=2), sum(h) filter (d>=2) from w"""
)
app = one(
    f"""with w as (select wid, sum(dur)/3600 h, wid in (select wid from excl_c) x from clean where {W} and platform='app-android' and dur>0 group by 1)
 select count(*), sum(h), count(*) filter (not x), sum(h) filter (not x) from w"""
)
tv = {}
for p in ("tv-android", "tv-tizen"):
    (allw,) = one(f"select count(distinct wid) from clean where {W} and platform='{p}'")
    all16 = one(f"select count(distinct wid), sum(dur)/3600 from clean where platform='{p}'")
    # heavy tail = global top-1% watchers (all platforms, table `top`), per the Q4 triage
    n, h, nx, hx = one(
        f"""with w as (select wid, sum(dur)/3600 h, wid not in (select wid from top) x from clean where {W} and platform='{p}' and dur>0 group by 1)
     select count(*), sum(h), count(*) filter (x), sum(h) filter (x) from w"""
    )
    tv[p] = {"allw": allw, "n": n, "h": h, "nx": nx, "hx": hx, "w16": all16[0], "hpw16": all16[1] / all16[0]}
webos = one(f"select count(*), avg((dur=0)::int) from clean where {W} and platform='tv-webos'")
q = duckdb.connect("cache/q1_clean.duckdb", read_only=True)
bk = q.execute(
    f"""select count(*), sum(play_duration)/3600,
  count(*) filter (play_duration=0), count(*) filter (play_duration>0 and play_duration<10), count(*) filter (play_duration>=10 and play_duration<60),
  count(*) filter (play_duration>=60 and play_duration<180), count(*) filter (play_duration>=180),
  sum(play_duration) filter (play_duration>=180)/3600, count(*) filter (play_duration is null)
  from plays_wib where referrer_group in {REFS} and play_duration<=86400 and CAST(wib_ts AS DATE) BETWEEN '{D0}' AND '{D1}'"""
).fetchone()
assert bk[8] == 0 and sum(bk[2:7]) == bk[0], "duration buckets must partition plays"

# ---------- 2. workbook ----------
wb = Workbook()
sumws, asm = wb.active, wb.create_sheet("Assumptions")
sumws.title = "Summary"
HDR, INP, BOLD = PatternFill("solid", fgColor="1F3864"), Font(color="0000FF"), Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")


def head(ws, row, vals):
    for i, v in enumerate(vals, 1):
        x = ws.cell(row, i, v)
        x.font = Font(bold=True, color="FFFFFF")
        x.fill = HDR
        x.alignment = WRAP


A: dict[str, str] = {}  # key -> absolute ref on Assumptions
asm["A1"] = "Assumptions: every input, with formula text. Blue = observed/chosen input; black = live formula. " + ILLUS
asm["A1"].font = BOLD
head(
    asm,
    3,
    [
        "Name",
        "Observed sample (30% sample, 15 full WIB days unless stated)",
        "Formula / source",
        "Projected full-platform estimate (illustrative: sample / 0.30)",
    ],
)
_r = [3]


def section(t):
    _r[0] += 2
    asm.cell(_r[0], 1, t).font = BOLD


def add(key, label, val, how, proj=False, fmt="#,##0.00"):
    _r[0] += 1
    r = _r[0]
    asm.cell(r, 1, label)
    b = asm.cell(r, 2, val)
    b.number_format = fmt
    if not str(val).startswith("="):
        b.font = INP
    asm.cell(r, 3, how)
    if proj:
        d = asm.cell(r, 4, f"=B{r}/{A['sample']}")
        d.number_format = fmt
    else:
        asm.cell(r, 4, "n/a (rate / ratio / parameter)")
    A[key] = f"Assumptions!$B${r}"
    return r


section("Global parameters")
add("sample", "Sampling rate", SAMPLE, "Given: 30% sample, assumed uniform", fmt="0%")
add("days", "Full WIB days in window", DAYS, f"dt BETWEEN {D0} AND {D1} (Feb 1 partial, excluded)", fmt="0")
add("ann", "Days per year (annualisation)", 365, "Per-day x 365", fmt="0")
add("tot", "All-platform watch hours, 15d", tot_hrs, "clean: sum(dur)/3600 in window", True)
add("apph", "app-android watch hours (all plays), 15d", app_hrs_all, "clean: platform='app-android'", True)

section("Lever 1: web-mobile direct -> app-android")
add(
    "wm_n",
    "web-mobile direct watchers (dur>0)",
    wm[0],
    "clean: platform='web-mobile', embed=false, dur>0; distinct wid",
    True,
    "#,##0",
)
add("wm_h", "web-mobile direct hours, 15d", wm[1], "sum(dur)/3600 over those plays", True)
add(
    "wm_hpw",
    "web-mobile direct hrs/watcher (15d)",
    f"={A['wm_h'].split('!')[1]}/{A['wm_n'].split('!')[1]}",
    "hours / watchers",
    fmt="0.000",
)
add("wm2_n", "  sensitivity: watchers with >=2 active days", wm[2], "same, HAVING count(distinct dt)>=2", True, "#,##0")
add("wm2_h", "  sensitivity: their hours, 15d", wm[3], "same", True)
add(
    "wm2_hpw",
    "  sensitivity: hrs/watcher",
    f"={A['wm2_h'].split('!')[1]}/{A['wm2_n'].split('!')[1]}",
    "hours / watchers",
    fmt="0.000",
)
add(
    "ap_n",
    "app-android watchers, raw (dur>0)",
    app[0],
    "clean: platform='app-android', dur>0; distinct wid",
    True,
    "#,##0",
)
add("ap_h", "app-android hours, raw", app[1], "sum(dur)/3600", True)
add(
    "ap_hpw",
    "app-android hrs/watcher, raw",
    f"={A['ap_h'].split('!')[1]}/{A['ap_n'].split('!')[1]}",
    "hours / watchers (includes anomalous ids)",
    fmt="0.000",
)
add(
    "apr_n",
    "app-android watchers, robust (excl. top1.duckdb excl_c ids)",
    app[2],
    "raw minus wids in table excl_c (410 anomalous ids)",
    True,
    "#,##0",
)
add("apr_h", "app-android hours, robust", app[3], "raw minus excl_c hours", True)
add(
    "apr_hpw",
    "app-android hrs/watcher, robust (HEADLINE)",
    f"={A['apr_h'].split('!')[1]}/{A['apr_n'].split('!')[1]}",
    "hours / watchers",
    fmt="0.000",
)
for k, v, r_ in zip(SC, (0.02, 0.05, 0.10), (0.25, 0.375, 0.50), strict=False):
    add(f"l1m_{k}", f"Migration share, {k}", v, "Chosen scenario parameter", fmt="0.0%")
    add(f"l1r_{k}", f"Gap realisation, {k}", r_, "Chosen: discounted for self-selection bias", fmt="0.0%")

section("Lever 2: Emtek embed (kapanlagi, merdeka, liputan6, dream)")
add(
    "e_p",
    "Plays, 4 referrers",
    bk[0],
    "q1_clean.plays: referrer_group in 4, play_duration<=86400, WIB date in window",
    True,
    "#,##0",
)
add("e_h", "Hours, 4 referrers", bk[1], "sum(play_duration)/3600", True)
for i, (key, lab) in enumerate(
    (
        ("e_0", "0 s"),
        ("e_10", ">0 and <10 s"),
        ("e_60", "10 s to <60 s"),
        ("e_180", "60 s to <180 s"),
        ("e_gt", ">=180 s (3+ min)"),
    ),
    2,
):
    add(key, f"Plays {lab}", bk[i], "count by play_duration bucket", True, "#,##0")
add("e_gth", "Hours in >=180 s plays", bk[7], "sum(play_duration)/3600 where >=180 s", True)
for k, v, r_ in zip(SC, (0.01, 0.03, 0.05), (0.25, 0.50, 0.75), strict=False):
    add(f"l2s_{k}", f"Share of non-3min plays shifted to 3+ min, {k}", v, "Chosen scenario parameter", fmt="0.0%")
    add(
        f"l2r_{k}",
        f"Realisation discount, {k}",
        r_,
        "Chosen: embed plays often auto-started; new 3+ min viewers likely shorter than self-selected existing ones",
        fmt="0%",
    )

section("Lever 3: Smart TV")
for p, t in tv.items():
    s = p.replace("tv-", "")
    add(f"{s}_all", f"{p} watchers, all plays", t["allw"], "distinct wid, any dur", True, "#,##0")
    add(f"{s}_n", f"{p} watchers (dur>0)", t["n"], "distinct wid with dur>0", True, "#,##0")
    add(f"{s}_h", f"{p} hours", t["h"], "sum(dur)/3600", True)
    add(
        f"{s}_hpw",
        f"{p} hrs/watcher (dur>0 watchers)",
        f"={A[f'{s}_h'].split('!')[1]}/{A[f'{s}_n'].split('!')[1]}",
        "hours / watchers",
        fmt="0.000",
    )
    add(
        f"{s}_nx",
        f"{p} watchers excluding global top-1% heavy watchers",
        t["nx"],
        "dur>0 watchers not in top1.duckdb table `top`",
        True,
        "#,##0",
    )
    add(f"{s}_hx", f"{p} hours excluding global top-1% watchers", t["hx"], "sum(dur)/3600 of those watchers", True)
    add(
        f"{s}_xpw",
        f"{p} hrs/watcher ex-global-top-1% (cross-check)",
        f"={A[f'{s}_hx'].split('!')[1]}/{A[f'{s}_nx'].split('!')[1]}",
        "hours / watchers",
        fmt="0.000",
    )
    add(
        f"{s}_w16",
        f"{p} watchers, all 16 days incl. partial (reconciles to Q4 ~82k / ~22k)",
        t["w16"],
        "all dt, distinct wid",
        fmt="#,##0",
    )
    add(
        f"{s}_hpw16",
        f"{p} hrs/watcher, all 16 days (reconciles to Q4 4.9 / 3.1)",
        t["hpw16"],
        "all dt, hours / distinct wid",
        fmt="0.000",
    )
for k, v in zip(SC, (0.10, 0.25, 0.50), strict=False):
    add(f"l3g_{k}", f"Growth in active TV watchers, {k}", v, "Chosen scenario parameter", fmt="0%")
add(
    "l3f", "New-cohort intensity factor (all scenarios)", 0.5, "Chosen: new users lighter than the heavy tail", fmt="0%"
)
add("wo_p", "tv-webos plays", webos[0], "clean: platform='tv-webos'", True, "#,##0")
add("wo_z", "tv-webos share of zero-duration plays", webos[1], "NOT SIZED until tracking fixed", fmt="0.0%")
for col, w_ in zip("ABCD", (58, 26, 70, 34), strict=False):
    asm.column_dimensions[col].width = w_
asm.freeze_panes = "A4"

# ---- calc tabs: formulas only, referencing Assumptions ----
R: dict[str, dict[str, int]] = {}


def calc(name, title, rows):
    """rows: (key, label, fn(scenario_key, col_letter)->formula or None, fmt, note). Columns B,C,D = Low,Base,High."""
    ws = wb.create_sheet(name)
    ws["A1"] = title
    ws["A1"].font = BOLD
    head(ws, 3, ["Row", "Low", "Base", "High", "Formula (text) / note"])
    R[name] = {}
    for i, (key, label, fn, fmt, note) in enumerate(rows, 4):
        R[name][key] = i
        ws.cell(i, 1, label)
        if fn is None:
            ws.cell(i, 1).font = BOLD
        else:
            for k, col in zip(SC, "BCD", strict=False):
                x = ws[f"{col}{i}"]
                x.value = fn(k, col)
                x.number_format = fmt
        ws.cell(i, 5, note).alignment = WRAP
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["E"].width = 90
    for col in "BCD":
        ws.column_dimensions[col].width = 16
    return ws


def per_day(ref):  # sample hours over 15d -> per day at 100% traffic (illustrative)
    return f"={ref}/{A['days']}/{A['sample']}"


# Lever 1
rows: list[tuple] = []
L1 = "L1_web_to_app"
for tag, lab, wn, whpw, ahpw in (
    ("", "HEADLINE (robust app-android, all direct web-mobile watchers)", "wm_n", "wm_hpw", "apr_hpw"),
    ("r", "Variant: raw app-android (incl. anomalous ids)", "wm_n", "wm_hpw", "ap_hpw"),
    ("w", "Sensitivity: robust app-android vs web-mobile watchers with >=2 active days", "wm2_n", "wm2_hpw", "apr_hpw"),
):
    rows += [
        (f"t{tag}", lab, None, "", ""),
        (f"n{tag}", "Web-mobile watchers (sample)", lambda k, c_, wn=wn: f"={A[wn]}", "#,##0", ""),
        (
            f"g{tag}",
            "Gap = app-android hrs/watcher - web hrs/watcher (15d)",
            lambda k, c_, whpw=whpw, ahpw=ahpw: f"={A[ahpw]}-{A[whpw]}",
            "0.000",
            "Association, not causal effect",
        ),
        (f"m{tag}", "Migration share", lambda k, c_: f"={A[f'l1m_{k}']}", "0.0%", ""),
        (f"r{tag}", "Gap realisation", lambda k, c_: f"={A[f'l1r_{k}']}", "0.0%", ""),
        (
            f"s{tag}",
            "Incremental hours, sample, 15d",
            lambda k, c_, tag=tag: f"={c_}{R_n(tag)}*{c_}{R_n(tag, 'm')}*{c_}{R_n(tag, 'g')}*{c_}{R_n(tag, 'r')}",
            "#,##0",
            "Formula: watchers x migrate% x gap x realisation",
        ),
        (
            f"d{tag}",
            "Incremental hours per day, 100% traffic (illustrative)",
            lambda k, c_, tag=tag: per_day(f"{c_}{R_n(tag, 's')}"),
            "#,##0",
            "Formula: sample 15d hours / 15 / 0.30",
        ),
    ]
R_idx = {}  # filled below (row numbers are deterministic: 4 + position)
for i, rw in enumerate(rows, 4):
    R_idx[rw[0]] = i


def R_n(tag, p="n"):
    return R_idx[f"{p}{tag}"]


calc(L1, "Lever 1: direct web-mobile -> app-android. " + ILLUS, rows)

# Lever 2
P, G = A["e_p"], A["e_gt"]
rows = [
    ("p", "Plays, 4 referrers (sample)", lambda k, c_: f"={P}", "#,##0", ""),
    ("z", "Share 0 s (bounce)", lambda k, c_: f"={A['e_0']}/{P}", "0.0%", ""),
    ("b", "Share >0 and <10 s", lambda k, c_: f"={A['e_10']}/{P}", "0.0%", ""),
    ("m", "Share 10 to <60 s", lambda k, c_: f"={A['e_60']}/{P}", "0.0%", ""),
    ("o", "Share 60 to <180 s", lambda k, c_: f"={A['e_180']}/{P}", "0.0%", ""),
    ("t", "Share >=180 s", lambda k, c_: f"={G}/{P}", "0.0%", ""),
    ("v1", "Share >=60 s (real viewing, 1 min)", lambda k, c_: f"=({A['e_180']}+{G})/{P}", "0.0%", ""),
    ("mt", "Mean duration of >=180 s plays (min)", lambda k, c_: f"={A['e_gth']}*60/{G}", "0.00", "hours x 60 / plays"),
    (
        "mo",
        "Mean duration of plays <180 s (min)",
        lambda k, c_: f"=({A['e_h']}-{A['e_gth']})*60/({P}-{G})",
        "0.00",
        "Netted off so only the gain is counted",
    ),
    ("pool", "Plays not already 3+ min (sample)", lambda k, c_: f"={P}-{G}", "#,##0", ""),
    ("sh", "Shift share", lambda k, c_: f"={A[f'l2s_{k}']}", "0.0%", ""),
    ("re", "Realisation discount", lambda k, c_: f"={A[f'l2r_{k}']}", "0%", ""),
    (
        "sp",
        "Shifted plays (sample, 15d)",
        lambda k, c_: f"={c_}13*{c_}14",
        "#,##0",
        "pool x shift share (also = plays that would be deep-link candidates; deep-link value NOT modelled)",
    ),
    (
        "s",
        "Incremental hours, sample, 15d",
        lambda k, c_: f"={c_}16*({c_}11-{c_}12)/60*{c_}15",
        "#,##0",
        "Formula: shifted plays x (mean 3+ min - mean <3 min) / 60 x realisation; assumes incremental, no cannibalisation",
    ),
    (
        "d",
        "Incremental hours per day, 100% traffic (illustrative)",
        lambda k, c_: per_day(f"{c_}17"),
        "#,##0",
        "Formula: sample 15d hours / 15 / 0.30",
    ),
]
L2 = "L2_embed"
calc(L2, "Lever 2: Emtek embed quality. " + ILLUS, rows)

# Lever 3
L3 = "L3_smart_tv"
GR = {"android": 5, "tizen": 8}  # growth-row numbers (asserted below)
rows = [
    (
        "t",
        "Per platform: incremental hours (sample, 15d) = watchers(dur>0) x growth x hrs/watcher x intensity factor",
        None,
        "",
        "",
    )
]
for s_ in ("android", "tizen"):
    rows += [
        (f"{s_}g", f"tv-{s_}: growth in active watchers", lambda k, c_: f"={A[f'l3g_{k}']}", "0%", ""),
        (
            f"{s_}s",
            f"tv-{s_}: incremental hours, sample, 15d",
            lambda k, c_, s_=s_: f"={A[f'{s_}_n']}*{c_}{GR[s_]}*{A[f'{s_}_hpw']}*{A['l3f']}",  # type: ignore[misc]
            "#,##0",
            "",
        ),
        (
            f"{s_}x",
            f"tv-{s_}: cross-check using ex-global-top-1% hrs/watcher (no intensity factor)",
            lambda k, c_, s_=s_: f"={A[f'{s_}_n']}*{c_}{GR[s_]}*{A[f'{s_}_xpw']}",  # type: ignore[misc]
            "#,##0",
            "Lower bound: new TV users behave like non-heavy watchers (global top-1% excluded)",
        ),
    ]
rows += [
    ("ts", "Total incremental hours, sample, 15d (headline)", lambda k, c_: f"={c_}6+{c_}9", "#,##0", ""),
    (
        "tx",
        "Total incremental hours, sample, 15d (ex-global-top-1% cross-check)",
        lambda k, c_: f"={c_}7+{c_}10",
        "#,##0",
        "",
    ),
    (
        "d",
        "Incremental hours per day, 100% traffic (illustrative)",
        lambda k, c_: per_day(f"{c_}11"),
        "#,##0",
        "Formula: sample 15d hours / 15 / 0.30",
    ),
    ("dx", "Cross-check per day, 100% traffic (illustrative)", lambda k, c_: per_day(f"{c_}12"), "#,##0", ""),
    ("w", "tv-webos: NOT SIZED. Plays / zero-duration share are on Assumptions; fix tracking first.", None, "", ""),
]
calc(L3, "Lever 3: Smart TV. " + ILLUS, rows)
assert (R[L3]["androidg"], R[L3]["tizeng"]) == (5, 8)
assert (R[L3]["androids"], R[L3]["tizens"], R[L3]["ts"], R[L3]["d"]) == (6, 9, 11, 13), R[L3]
assert (R[L2]["sp"], R[L2]["s"], R[L2]["d"]) == (16, 17, 18), R[L2]
assert (R[L2]["pool"], R[L2]["sh"], R[L2]["re"], R[L2]["mt"], R[L2]["mo"]) == (13, 14, 15, 11, 12), R[L2]

# ---- Summary ----
sumws["A1"] = "Business Opportunity Summary"
sumws["A1"].font = Font(bold=True, size=14)
sumws["A2"] = "Incremental watch hours per day at 100% traffic, " + ILLUS
head(
    sumws,
    4,
    [
        "Lever",
        "Observed baseline (sample, 15d)",
        "Low (hrs/day)",
        "Base (hrs/day)",
        "High (hrs/day)",
        "Annualised Base (hrs/yr)",
        "Base as % of baseline all-platform hours",
        "Key risk",
    ],
)
d1, d2, d3 = R[L1]["d"], R[L2]["d"], R[L3]["d"]


def T(ref, f="#,##0"):
    return f'TEXT({ref},"{f}")'


lev = [
    (
        "1. Direct web-mobile -> app-android migration",
        f'="Direct web-mobile watchers "&{T(A["wm_n"])}&" at "&{T(A["wm_hpw"], "0.00")}&" h each vs app-android (robust) "&{T(A["apr_hpw"], "0.00")}&" h"',
        L1,
        d1,
        "Self-selection: movers are likely already heavier; gap is association, not causal. Cookie ids overstate people.",
    ),
    (
        "2. Emtek partner embed quality",
        None,
        L2,
        d2,
        "Embed plays may be auto-started; shifting intent may be unattainable. Shift/realisation are assumed, not measured.",
    ),
    (
        "3. Smart TV growth (tv-android + tv-tizen)",
        None,
        L3,
        d3,
        "New TV users are lighter than the heavy tail (see ex-global-top-1% cross-check). tv-webos not sized (tracking broken).",
    ),
]
lev[1] = (
    lev[1][0],
    f'={T(A["e_p"])}&" plays; "&{T(f"{L2}!B5", "0%")}&" are 0 s, "&{T(f"{L2}!B9", "0%")}&" reach 3+ min (mean "&{T(f"{L2}!B11", "0.0")}&" min)"',
    *lev[1][2:],
)
lev[2] = (
    lev[2][0],
    f'="tv-android "&{T(A["android_n"])}&" watchers at "&{T(A["android_hpw"], "0.0")}&" h; tv-tizen "&{T(A["tizen_n"])}&" at "&{T(A["tizen_hpw"], "0.0")}&" h"',
    *lev[2][2:],
)
for i, (name, base, sh, dr, risk) in enumerate(lev, 5):
    sumws.cell(i, 1, name)
    sumws.cell(i, 2, base)
    for col, sc in zip("CDE", "BCD", strict=False):
        sumws[f"{col}{i}"] = f"={sh}!{sc}{dr}"
        sumws[f"{col}{i}"].number_format = "#,##0"
    sumws[f"F{i}"] = f"=D{i}*{A['ann']}"
    sumws[f"F{i}"].number_format = "#,##0"
    sumws[f"G{i}"] = f"=D{i}*{A['days']}/{A['tot'].replace('$B$', '$D$')}"
    sumws[f"G{i}"].number_format = "0.00%"
    sumws.cell(i, 8, risk)
    for ci in range(1, 9):
        sumws.cell(i, ci).alignment = WRAP
sumws["A9"] = (
    "Denominator for column G: all-platform 15d hours projected to 100% traffic (Assumptions, Projected column). Hours/day: Low/Base/High scenarios are on each lever tab. "
    "Estimates are bounds under stated assumptions, not forecasts; see Caveats."
)
for col, w_ in zip("ABCDEFGH", (38, 60, 14, 14, 14, 18, 18, 60), strict=False):
    sumws.column_dimensions[col].width = w_

CAV = [
    "Self-selection: watchers who would move from web to the app are probably already heavier or more committed; the app-android vs web gap is an association, not a causal effect. Realisation (25-50%) only partly discounts this.",
    "Cookie-based web ids overstate 'people' (most web ids are single-play) and understate per-person hours; the >=2 active day sensitivity shrinks this but is itself biased towards loyal users.",
    "app-android hrs/watcher is inflated by a heavy tail and anomalous ids (one id holds ~60k hours); the headline excludes the 410 ids in excl_c, the raw variant is shown beside it.",
    "Only 15 days of data (Feb 2-16, 2020 WIB), one short window; no seasonality, no COVID-era behaviour change; Feb 1 (partial WIB day) is excluded.",
    "WIB date = UTC+7 on play_time. play_duration is the player-reported watch time and need not match end_time - play_time; all hours use play_duration (<=24h).",
    "Projection to 100% traffic = sample / 0.30 and annualisation = per-day x 365: illustrative orders of magnitude assuming uniform 30% sampling (unverified; watcher counts do not scale linearly if sampling is by play).",
    "Embed plays are often auto-started on partner pages: a short play may reflect page design, not weak intent, so shifting 1-5% of non-3 min plays into 3+ min sessions may be unattainable. Shifted plays are assumed incremental (no cannibalisation of app/web viewing). App deep-links are an unmodelled option.",
    "Smart TV: new cohorts are assumed to watch at 50% of current hrs/watcher; the current figure is driven by a heavy tail (ex-global-top-1% cross-check is ~1.2-1.3 h/watcher; the headline 50% factor is therefore NOT a lower bound). tv-webos is NOT sized: ~99.8% of plays have zero duration, so tracking must be fixed first.",
    "Levers overlap (a web-mobile viewer may also arrive via an Emtek embed) and are not additive; no costs, conversion funnels or product feasibility are modelled.",
]
cv = wb.create_sheet("Caveats")
cv["A1"] = "Caveats: why these are bounds under assumptions, not promises"
cv["A1"].font = BOLD
for n, caveat in enumerate(CAV, 3):
    cv.cell(n, 1, f"{n - 2}. {caveat}").alignment = WRAP
cv.column_dimensions["A"].width = 150
wb.move_sheet("Caveats", offset=0)

# ---------- 3. save, recalc, self-check ----------
tmp = Path(tempfile.mkdtemp(dir="cache/tmp")).resolve()  # snap soffice cannot see /tmp
wb.save(tmp / "in.xlsx")
soffice = shutil.which("soffice") or shutil.which("libreoffice")
assert soffice, "LibreOffice needed to recalculate and verify formulas"
subprocess.run(
    [soffice, "--headless", "--convert-to", "xlsx", "--outdir", str(tmp / "out"), str(tmp / "in.xlsx")],
    check=True,
    capture_output=True,
    timeout=180,
)
rc = load_workbook(tmp / "out" / "in.xlsx", data_only=True)
bad = [
    (s.title, x.coordinate, x.value)
    for s in rc
    for row in s.iter_rows()
    for x in row
    if isinstance(x.value, str) and x.value.startswith(("#", "Err:"))
]
assert not bad, bad

# independent Python recompute of Base/Low/High per-day hours
ratio = DAYS * SAMPLE
exp = {}
gap = app[3] / app[2] - wm[1] / wm[0]
exp[1] = [wm[0] * m * gap * r_ / ratio for m, r_ in ((0.02, 0.25), (0.05, 0.375), (0.10, 0.50))]
pool, g_n = bk[0] - bk[6], bk[6]
mt, mo = bk[7] * 60 / g_n, (bk[1] - bk[7]) * 60 / pool
exp[2] = [pool * s_ * (mt - mo) / 60 * r_ / ratio for s_, r_ in ((0.01, 0.25), (0.03, 0.50), (0.05, 0.75))]
exp[3] = [sum(t["n"] * g_ * t["h"] / t["n"] * 0.5 for t in tv.values()) / ratio for g_ in (0.10, 0.25, 0.50)]
S = rc["Summary"]
got = {i: [S.cell(i + 4, col).value for col in (3, 4, 5)] for i in (1, 2, 3)}
for i, e in exp.items():
    for a, b in zip(e, got[i], strict=False):
        assert abs(a - b) <= 1e-6 * max(1, abs(a)), (i, e, got[i])
# reconcile baselines (15d vs known 16d Q4 numbers; 15d must be within 10%)
assert abs(tv["tv-android"]["w16"] - 82_000) < 1_000 and abs(tv["tv-tizen"]["w16"] - 22_000) < 1_000
assert abs(tv["tv-android"]["hpw16"] - 4.9) < 0.2 and abs(tv["tv-tizen"]["hpw16"] - 3.1) < 0.2
assert abs(app_hrs_all / tot_hrs - 0.498) < 0.03 and webos[1] > 0.99

shutil.copy(tmp / "out" / "in.xlsx", OUT_XLSX)  # recalculated copy: formulas + cached values
shutil.rmtree(tmp)
OUT_MD.parent.mkdir(exist_ok=True)


def f(v):
    return f"{v:,.0f}"


md = [
    "# Opportunity sizing: 3 levers (Low / Base / High)",
    "",
    f"Window: 15 full WIB days ({D0} to {D1}); 30% sample. Incremental watch hours per day at 100% traffic, {ILLUS}.",
    "",
    "| Lever | Observed baseline (sample, 15d) | Low hrs/day | Base hrs/day | High hrs/day | Annualised Base hrs/yr | Base % of all-platform hours | Key risk |",
    "|---|---|---|---|---|---|---|---|",
]
for i in (5, 6, 7):
    md.append(
        "| "
        + " | ".join(
            [
                S.cell(i, 1).value,
                S.cell(i, 2).value,
                *(f(S.cell(i, j).value) for j in (3, 4, 5, 6)),
                f"{S.cell(i, 7).value:.2%}",
                S.cell(i, 8).value,
            ]
        )
        + " |"
    )
md += ["", "Full formulas: " + str(OUT_XLSX) + " (Assumptions + one tab per lever).", "", "## Caveats", ""] + [
    f"- {t}" for t in CAV
]
OUT_MD.write_text("\n".join(md) + "\n")
print("OK", {i: [round(x) for x in got[i]] for i in got})
for i in (5, 6, 7):
    print(S.cell(i, 2).value)
print(
    "buckets 0/<10/<60/<180/>=180:",
    [round(x / bk[0], 4) for x in bk[2:7]],
    "mean>=3min",
    round(mt, 2),
    "mean<3min",
    round(mo, 2),
)
print("wm", wm, "app", app, "tv", tv, "webos", webos, "tot", tot_hrs, app_hrs_all)
