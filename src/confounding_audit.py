"""Login / ad / buffering confounding audit, stratified version. Run from the project root.
Builds cache/confounding.duckdb (clean plays + watcher/hour/date), writes CSVs to reports/confounding/.
Cleaning = vidio_aprian_question_1.ipynb rules: latest end_time per hash_play_id, end>=play, duration<=24h, zeros kept.
"""

from pathlib import Path

import duckdb
import pandas as pd

OUT = Path("reports/confounding")
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect("cache/confounding.duckdb")
con.execute("SET memory_limit='5GB'; SET threads=4; SET temp_directory='cache/tmp'")
con.execute("""CREATE OR REPLACE TABLE clean AS
WITH d AS (SELECT hash_watcher_id, is_login, has_ad, completed, buffer_duration, play_duration, platform,
  playback_location, content_type,
    end_time, play_time,
    row_number() OVER (PARTITION BY hash_play_id ORDER BY end_time DESC, play_time DESC, play_duration DESC,
        hash(platform, playback_location, content_type, referrer_group)) rn
    FROM read_parquet('data/parquet/*/*.parquet', hive_partitioning=true))
SELECT hash(hash_watcher_id) AS wid,  -- 64-bit hash instead of the string: collisions negligible at ~10M ids
    is_login, has_ad, completed, buffer_duration, play_duration, platform, playback_location, content_type,
    hour(play_time + INTERVAL 7 HOUR) AS hr,
    CAST(play_time + INTERVAL 7 HOUR AS DATE) AS dt  -- WIB = UTC+7 (assumption from Q1)
FROM d WHERE rn = 1 AND end_time >= play_time AND play_duration <= 86400""")
n = con.execute("select count(*) from clean").fetchall()[0][0]
assert n == 23_559_900, n  # must match the Q1 notebook

STRAT = "platform||'|'||playback_location||'|'||content_type"


def standardize(flag, strat, label):
    """Direct standardization to the overall stratum mix; strata kept only with n>=1000 in both groups."""
    con.execute(
        f"CREATE OR REPLACE TEMP TABLE g AS SELECT {strat} s, {flag}::int f, play_duration d, count(*) k FROM clean "
        "GROUP BY ALL"
    )
    con.execute(
        """CREATE OR REPLACE TEMP TABLE ok AS SELECT s, sum(k) N, sum(k) FILTER (f=1) ny, sum(k) FILTER (f=0) nn FROM g
  GROUP BY s
                   HAVING coalesce(sum(k) FILTER (f=1),0)>=1000 AND coalesce(sum(k) FILTER (f=0),0)>=1000"""
    )
    tot = con.execute("select sum(N) from ok").fetchall()[0][0]
    res = {}
    for f in (1, 0):
        res[f] = con.execute(
            f"""WITH w AS (SELECT g.d, g.k*(ok.N/{tot})/(CASE WHEN {f}=1 THEN ok.ny ELSE ok.nn END) wt FROM g JOIN ok
  USING(s) WHERE g.f={f}),
            a AS (SELECT d, sum(wt) wt FROM w GROUP BY d), c AS (SELECT d, wt, sum(wt) OVER (ORDER BY d) cum FROM a)
            SELECT (SELECT sum(d*wt)/60 FROM a), (SELECT min(d) FROM c WHERE cum>=0.5), (SELECT sum(wt) FILTER (d=0)
  FROM a)"""
        ).fetchall()[0]
    raw = (
        con.execute(
            f"select {flag}::int f, avg(play_duration)/60, median(play_duration), avg((play_duration=0)::int) "
            "from clean group by 1"
        )
        .df()
        .set_index("f")
    )
    rows = [
        (label, m, raw.iloc[:, i][1], raw.iloc[:, i][0], res[1][i], res[0][i], res[1][i] / res[0][i])
        for i, m in enumerate(["mean_min", "median_s", "zero_rate"])
    ]
    return pd.DataFrame(rows, columns=["test", "metric", "raw_Y", "raw_N", "std_Y", "std_N", "std_ratio"])


def strata_table(flag, name):
    w = con.execute(
        f"""SELECT {STRAT} stratum, {flag} f, count(*) n, avg(play_duration)/60 mean_min, median(play_duration) med_s,
        avg((play_duration=0)::int) zero FROM clean GROUP BY ALL"""
    ).df()
    w = w.pivot(index="stratum", columns="f", values=["n", "mean_min", "med_s", "zero"])
    w.columns = [f"{a}_{'Y' if b else 'N'}" for a, b in w.columns]
    w = w.reset_index()
    w["N"] = w.n_Y.fillna(0) + w.n_N.fillna(0)
    w["directional"] = (w.n_Y.fillna(0) < 1000) | (w.n_N.fillna(0) < 1000)  # n<1000 in a group
    w.sort_values("N", ascending=False).to_csv(OUT / f"strata_{name}.csv", index=False)


std = pd.concat(
    [
        standardize("is_login", STRAT, "login"),
        standardize("is_login", STRAT + "||'|ad'||has_ad::int", "login | +has_ad strata"),
        standardize("has_ad", STRAT, "ad"),
        standardize("has_ad", STRAT + "||'|login'||is_login::int", "ad | +is_login strata"),
    ]
)
std.to_csv(OUT / "std_results.csv", index=False)
print(std.round(3).to_string())
strata_table("is_login", "login")
strata_table("has_ad", "ad")

# ---- Task B: buffering (completed is null for livestream, so VOD + catchup only) ----
con.execute("""CREATE OR REPLACE TABLE v AS SELECT *,
 CASE WHEN play_duration<60 THEN '1: <1m' WHEN play_duration<300 THEN '2: 1-5m' WHEN play_duration<900 THEN '3: 5-15m'
      WHEN play_duration<1800 THEN '4: 15-30m' WHEN play_duration<3600 THEN '5: 30-60m' ELSE '6: >60m' END b
 FROM clean WHERE completed IS NOT NULL""")
con.execute(
    """select b, count(*) n, avg(completed::int) comp, avg((buffer_duration>0)::int) buf_rate,
  avg((buffer_duration>30)::int) buf30_rate,
  sum(buffer_duration)/nullif(sum(play_duration)/60,0) buf_sec_per_min_pooled from v group by 1 order by 1"""
).df().to_csv(OUT / "bucket.csv", index=False)
con.execute(
    "select b, content_type ct, (buffer_duration>0) buffered, count(*) n, avg(completed::int) comp from v group by all"
).df().to_csv(OUT / "bucket_ct_buffered.csv", index=False)
con.execute(
    """select b, CASE WHEN buffer_duration=0 THEN 'a: 0' WHEN buffer_duration/(play_duration/60)<=1 THEN 'b: 0-1'
  WHEN buffer_duration/(play_duration/60)<=5 THEN 'c: 1-5'
  WHEN buffer_duration/(play_duration/60)<=15 THEN 'd: 5-15' ELSE 'e: >15' END r, count(*) n, avg(completed::int) comp
  from v where play_duration>0 and content_type='vod' group by all"""
).df().to_csv(OUT / "intensity.csv", index=False)


def std_comp(strat, label, buf="buffer_duration>0", where="true"):
    d = con.execute(
        f"select {strat} s, ({buf}) f, count(*) n, avg(completed::int) comp from v where {where} group by all"
    ).df()
    w = d.pivot(index="s", columns="f", values=["n", "comp"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    ok = w[(w.n_True >= 1000) & (w.n_False >= 1000)]
    N = ok.n_True + ok.n_False
    wt = N / N.sum()
    return dict(
        model=label,
        unbuffered=(ok.comp_False * wt).sum(),
        buffered=(ok.comp_True * wt).sum(),
        diff_pp=((ok.comp_True - ok.comp_False) * wt).sum() * 100,
    )


bstd = pd.DataFrame(
    [
        std_comp("b", "bucket"),
        std_comp("b||'|'||content_type", "bucket x content"),
        std_comp("b||'|'||content_type", ">30s vs <=30s, bucket x content", "buffer_duration>30"),
        std_comp("b", "VOD, duration>0, bucket", where="play_duration>0 and content_type='vod'"),
    ]
)
bstd.to_csv(OUT / "buffer_std.csv", index=False)
print(bstd.round(4).to_string())
