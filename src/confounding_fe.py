"""High-dimensional fixed-effects OLS (linear probability for binary outcomes) for login, ads and buffering.
Run src/confounding_audit.py first (builds cache/confounding.duckdb). Writes reports/confounding/fe_results.csv.
Own numpy implementation: FWL with alternating-projection demeaning, watcher-clustered SEs.
No regression library installed.
shortcut: SEs have no small-cluster dof correction (10M clusters, harmless);
upgrade to pyfixest if more estimators are needed.
"""

import os
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

con = duckdb.connect("cache/confounding.duckdb", read_only=True)
con.execute("SET memory_limit='5GB'; SET threads=4")


def codes(*arrs):
    """Dense integer code of the combination of the given non-negative int arrays."""
    key = arrs[0].astype(np.int64)
    for a in arrs[1:]:
        key = key * (int(a.max()) + 1) + a
    return np.unique(key, return_inverse=True)[1].astype(np.int32)


ITERS: list[int] = []


MAXIT = int(os.environ.get("FE_MAXIT", 100))  # convergence check: FE_MAXIT=600 FE_ONLY='4 =' FE_Q=buffer FE_OUT=x.csv
ONLY, ONLYQ = os.environ.get("FE_ONLY"), os.environ.get("FE_Q")
DEST = os.environ.get("FE_OUT", "fe_results.csv")


def demean(v, fes, w, tol=1e-6, maxit=None):
    maxit = maxit or MAXIT
    """Residualize v on all FE sets (weighted). One FE: exact in one pass. Several: alternating projections."""
    v = v.astype(np.float64).copy()
    den = [np.bincount(f, weights=w) for f in fes]
    tol *= v.std() + 1e-12  # relative to the variable's scale
    for it in range(maxit):  # noqa: B007 (`it` is read after the loop)
        move = 0.0
        for f, d in zip(fes, den, strict=False):
            m = np.bincount(f, weights=w * v) / d
            v -= m[f]
            move = max(move, np.abs(m).max())
        if len(fes) == 1 or move < tol:
            break
    ITERS.append(it + 1)
    return v


def fit(df, ys, xs, fes, cluster, w=None):
    """Return rows [outcome, coef/se per x] for each y in ys, FE sets fes (list of int arrays, may be empty)."""
    n = len(cluster)
    w = np.ones(n) if w is None else w
    X = np.column_stack([x.astype(np.float64) for x in xs])
    if fes:
        X = np.column_stack([demean(X[:, j], fes, w) for j in range(X.shape[1])])
    else:  # no FE: add an intercept via weighted-mean centering
        X = X - np.average(X, axis=0, weights=w)
    A = X.T @ (X * w[:, None])
    Ainv = np.linalg.inv(A)
    cl = np.unique(cluster, return_inverse=True)[1]
    G = cl.max() + 1
    rows = []
    for name, y in ys.items():
        yt = demean(y, fes, w) if fes else y - np.average(y, weights=w)
        beta = Ainv @ (X.T @ (yt * w))
        u = yt - X @ beta
        S = np.column_stack([np.bincount(cl, weights=w * X[:, j] * u, minlength=G) for j in range(X.shape[1])])
        V = Ainv @ (S.T @ S) @ Ainv
        for j, xn in enumerate(df):
            rows.append(dict(outcome=name, term=xn, coef=beta[j], se=np.sqrt(V[j, j]), n=n, clusters=G))
    return rows


def run(question, spec, d, ys, xnames, models, out, treat_col=None):
    """models: list of (label, fe_keys, extra_x, mask, weighted).
    FE keys name columns of d; mask restricts the sample."""
    for label, fe_keys, extra, mask, weighted in models:
        if (ONLY and ONLY not in label) or (ONLYQ and not question.startswith(ONLYQ)):
            continue
        t = time.time()
        sub = {k: v[mask] for k, v in d.items()} if mask is not None else d
        fes = [codes(*[sub[k] for k in key]) if isinstance(key, tuple) else codes(sub[key]) for key in fe_keys]
        w = (1.0 / np.bincount(codes(sub["wid"]))[codes(sub["wid"])]) if weighted else None
        w = w * len(w) / w.sum() if w is not None else None  # rescale so weights average 1
        rows = fit(xnames + extra, {k: sub[k] for k in ys}, [sub[x] for x in xnames + extra], fes, sub["wid"], w)
        for r in rows:
            if r["term"] in xnames:
                out.append(dict(question=question, spec=spec, model=label, **r))
                print(f"   {r['outcome']}: {r['coef']:+.5f} (se {r['se']:.5f}) n={r['n']}", flush=True)
        print(f"{question} | {label}: {time.time()-t:.0f}s, max demean passes {max(ITERS, default=0)}", flush=True)
        ITERS.clear()


STRAT_SQL = """JOIN (SELECT platform, playback_location, content_type, row_number() OVER () sid
   FROM (SELECT DISTINCT platform, playback_location, content_type FROM clean))
   s USING (platform, playback_location, content_type)"""
cols = f"""SELECT wid, s.sid strat, hr, (dt - DATE '2020-02-01')::int dayn, is_login::int login, has_ad::int ad,
  play_duration,
  play_duration/60 mins, ln(1+play_duration) logsec, (play_duration=0)::int zero, completed::int comp, buffer_duration,
  (buffer_duration>0)::int buf, (buffer_duration>30)::int buf30,
  CASE WHEN play_duration<60 THEN 1 WHEN play_duration<300 THEN 2 WHEN play_duration<900 THEN 3 WHEN play_duration<1800
  THEN 4 WHEN play_duration<3600 THEN 5 ELSE 6 END bucket,
  floor(ln(play_duration+1)*4)::int fine, (content_type='vod')::int isvod, (content_type='livestreaming')::int islive
  FROM clean {STRAT_SQL}"""
d = {k: v for k, v in con.execute(cols).fetchnumpy().items()}
d = {k: (np.ma.filled(v, 0) if np.ma.isMaskedArray(v) else v) for k, v in d.items()}
d["wid"] = np.unique(d["wid"], return_inverse=True)[1].astype(np.int32)  # dense watcher code
print("rows", len(d["wid"]), flush=True)
cnt = np.bincount(d["wid"])
multi = cnt[d["wid"]] >= 2  # singletons carry no within-watcher information
out: list[dict] = []
Y3 = ["mins", "logsec", "zero"]
cellkey = ("strat", "hr")

# ---- LOGIN: watcher FE impossible (0 watchers switch login status) ----
run(
    "login",
    "play-level",
    d,
    Y3,
    ["login"],
    [
        ("0 none", [], [], None, False),
        ("1 platform x embed x content FE", ["strat"], [], None, False),
        ("2 + hour-of-day (strata x hour) + date FE", [cellkey, "dayn"], [], None, False),
        ("3 = 2 + has_ad control", [cellkey, "dayn"], ["ad"], None, False),
        ("4 = 3, each watcher weighted once", [cellkey, "dayn"], ["ad"], None, True),
    ],
    out,
)

# ---- ADS: watcher FE identified off 530k watchers who see both ad and no-ad plays ----
run(
    "ad",
    "play-level",
    d,
    Y3,
    ["ad"],
    [
        ("0 none", [], [], None, False),
        ("1 strata FE", ["strat"], [], None, False),
        ("2 + hour (strata x hour) + date FE", [cellkey, "dayn"], [], None, False),
        ("3 = 2 + login control", [cellkey, "dayn"], ["login"], None, False),
        ("3b = 3, watchers with >=2 plays (same sample as 4)", [cellkey, "dayn"], ["login"], multi, False),
        ("4 = 3 + watcher FE", [cellkey, "dayn", "wid"], ["login"], multi, False),
    ],
    out,
)

# ---- BUFFERING: completion, VOD+catchup only (completed null for livestream) ----
comp_ok = d["islive"] == 0  # completed is non-null exactly when content_type != livestreaming
for samp, mask0 in [
    ("all VOD+catchup", comp_ok),
    ("VOD, duration>0", comp_ok & (d["isvod"] == 1) & (d["play_duration"] > 0)),
]:
    sub = {k: v[mask0] for k, v in d.items()}
    sub["multi"] = np.bincount(sub["wid"])[sub["wid"]] >= 2
    for treat in ["buf", "buf30"]:
        run(
            f"buffer:{treat}",
            samp,
            sub,
            ["comp"],
            [treat],
            [
                ("0 none", [], [], None, False),
                ("1 duration bucket x content FE", [("bucket", "isvod")], [], None, False),
                ("2 fine duration (log bins) x content FE", [("fine", "isvod")], [], None, False),
                (
                    "3 = 2 + platform x location x content x hour + date",
                    [("fine", "isvod"), cellkey, "dayn"],
                    [],
                    None,
                    False,
                ),
                ("3b = 3, watchers with >=2 plays", [("fine", "isvod"), cellkey, "dayn"], [], sub["multi"], False),
                ("4 = 3 + watcher FE", [("fine", "isvod"), cellkey, "dayn", "wid"], [], sub["multi"], False),
            ],
            out,
        )

res = pd.DataFrame(out)
res["lo"] = res.coef - 1.96 * res.se
res["hi"] = res.coef + 1.96 * res.se
Path("reports/confounding").mkdir(parents=True, exist_ok=True)
res.to_csv("reports/confounding/" + DEST, index=False, float_format="%.6g")
print(res.round(4).to_string())
