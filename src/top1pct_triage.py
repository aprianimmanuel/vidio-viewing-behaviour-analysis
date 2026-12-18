"""Top-1% watcher integrity triage. Run from project root. Builds cache/top1.duckdb, writes CSVs to reports/top1pct/.
Cleaning = same rules as confounding_audit.py (latest end_time per hash_play_id, end>=play, duration<=24h, zeros kept).
WIB = UTC+7.
"""

from pathlib import Path

import duckdb

OUT = Path("reports/top1pct")
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect("cache/top1.duckdb")
con.execute("SET memory_limit='5GB'; SET threads=4; SET temp_directory='cache/tmp'")


def show(name, sql):
    df = con.execute(sql).df()
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n== {name}\n{df.round(3).to_string(index=False)}")
    return df


con.execute("""CREATE OR REPLACE TABLE clean AS
WITH d AS (SELECT hash(hash_watcher_id) wid, hash_content_id cid, is_login, platform, playback_location, content_type,
  play_time, end_time, play_duration,
    row_number() OVER (PARTITION BY hash_play_id ORDER BY end_time DESC, play_time DESC, play_duration DESC,
        hash(platform, playback_location, content_type, referrer_group)) rn
    FROM read_parquet('data/parquet/*/*.parquet', hive_partitioning=true))
SELECT wid, cid, is_login, platform, playback_location = 'embed' AS embed, content_type, play_time, end_time,
  play_duration AS dur,
    CAST(play_time + INTERVAL 7 HOUR AS DATE) AS dt
FROM d WHERE rn = 1 AND end_time >= play_time AND play_duration <= 86400""")
assert con.execute("select count(*) from clean").fetchone()[0] == 23_559_900

# watcher-level totals; top 1% = first ceil(1% of watchers) by hours (ties broken by wid, deterministic)
con.execute("""CREATE OR REPLACE TABLE w AS SELECT wid, sum(dur)/3600 AS hrs, count(*) plays FROM clean GROUP BY wid""")
con.execute("""CREATE OR REPLACE TABLE top AS SELECT wid, hrs, plays FROM w ORDER BY hrs DESC, wid
  LIMIT (SELECT ceil(count(*)*0.01)::int FROM w)""")
show(
    "top1_check",
    "select (select count(*) from w) watchers, count(*) top_n, sum(hrs) top_hrs, sum(hrs)/(select sum(hrs) "
    "from w) share, min(hrs) min_hrs from top",
)

con.execute("CREATE OR REPLACE TABLE tp AS SELECT c.* FROM clean c SEMI JOIN top USING (wid)")

# per-watcher overlap on [play_time,end_time]: union coverage via running max end;
# peak concurrency via +1/-1 event sweep
con.execute("""CREATE OR REPLACE TABLE ov AS
WITH s AS (SELECT wid, play_time p, end_time e, max(end_time) OVER (PARTITION BY wid ORDER BY play_time,
  end_time ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) pm FROM tp),
u AS (SELECT wid, sum(epoch(e - p)) tot, sum(epoch(e - greatest(p, coalesce(pm, p)))) FILTER (e > coalesce(pm, p)) cov
  FROM s GROUP BY wid),
ev AS (SELECT wid, p t, 1 d FROM s WHERE e > p UNION ALL SELECT wid, e, -1 FROM s WHERE e > p),
cc AS (SELECT wid, sum(d) OVER (PARTITION BY wid ORDER BY t, d ROWS UNBOUNDED PRECEDING) c FROM ev),
pk AS (SELECT wid, max(c) peak FROM cc GROUP BY wid)
SELECT u.wid, 1 - cov / nullif(tot, 0) AS overlap_ratio, coalesce(peak, 0) AS peak_conc FROM u LEFT JOIN pk
  USING (wid)""")

con.execute("""CREATE OR REPLACE TABLE feat AS
WITH day AS (SELECT wid, dt, sum(dur)/3600 h, count(*) n, count(*) FILTER (dur = 0) nz FROM tp GROUP BY ALL),
dd AS (SELECT wid, count(*) active_days, max(h) max_day_h, max(n) max_day_plays, max(nz) max_day_zero FROM day
  GROUP BY wid),
cnt AS (SELECT wid, cid, sum(dur)/3600 h, count(*) n FROM tp GROUP BY ALL),
ct AS (SELECT wid, max_by(h, h) top_c_h, max_by(n, h) top_c_n, count(*) n_content FROM cnt GROUP BY wid),
pf AS (SELECT wid, platform, sum(dur) h, count(*) n FROM tp GROUP BY ALL),
pp AS (SELECT wid, max_by(platform, h*1e9 + n) main_platform, count(*) n_platforms FROM pf GROUP BY wid),
fl AS (SELECT wid, bool_or(is_login) any_login, bool_and(embed) all_embed, avg(dur) avg_play_s,
  any_value(content_type) ct0,
         count(*) FILTER (content_type='livestreaming') live_n, count(*) n FROM tp GROUP BY wid)
SELECT t.wid, t.hrs, t.plays, dd.active_days, t.hrs/dd.active_days hrs_per_active_day, dd.max_day_h, dd.max_day_plays,
  dd.max_day_zero,
  ct.top_c_h/t.hrs top_content_share, ct.top_c_n, ct.n_content, pp.main_platform, pp.n_platforms, fl.any_login,
  fl.all_embed, fl.avg_play_s,
  fl.live_n/fl.n live_share, ov.overlap_ratio, ov.peak_conc
FROM top t JOIN dd USING (wid) JOIN ct USING (wid) JOIN pp USING (wid) JOIN fl USING (wid) JOIN ov USING (wid)""")

# flags (thresholds from the brief; overlap/loop thresholds are judgement calls, see report)
con.execute("""CREATE OR REPLACE TABLE flagged AS SELECT *,
  (hrs_per_active_day > 16)                         AS f_avg16,
  (max_day_h > 24)                                  AS f_day24,
  (overlap_ratio > 0.5 AND peak_conc >= 3)          AS f_overlap,
  (top_content_share > 0.95 AND avg_play_s < 120 AND live_share < 0.5) AS f_clip_loop,
  (top_content_share > 0.95 AND live_share >= 0.5)  AS f_channel_loop,
  (NOT any_login AND all_embed)                     AS f_anon_embed,
  (max_day_plays > 500 OR max_day_zero > 500)       AS f_burst
FROM feat""")
show(
    "flag_counts",
    """select count(*) n, sum(hrs) hrs, count(*) filter(f_avg16) avg16, count(*) filter(f_day24) day24, count(*)
  filter(f_overlap) overlap,
  count(*) filter(f_clip_loop) clip_loop, count(*) filter(f_channel_loop) channel_loop, count(*)
  filter(f_anon_embed) anon_embed, count(*) filter(f_burst) burst from flagged""",
)

# mutually exclusive buckets, priority c > d > b > a
con.execute("""CREATE OR REPLACE TABLE bucket AS SELECT *,
 CASE WHEN f_avg16 OR f_day24 OR f_overlap OR f_clip_loop OR f_burst OR f_anon_embed THEN 'c_anomalous'
      WHEN main_platform LIKE 'web-%' AND NOT any_login THEN 'd_web_anonymous'
      WHEN main_platform LIKE 'tv-%' THEN 'b_live_tv_box'
      ELSE 'a_clean_engaged' END AS bucket FROM flagged""")
seg = show(
    "segmentation",
    """select bucket, count(*) watchers, round(100.0*count(*)/(select count(*) from bucket),2) pct_top1_watchers,
  sum(hrs) hrs,
  round(100*sum(hrs)/(select sum(hrs) from bucket),2) pct_top1_hrs, round(100*sum(hrs)/(select sum(hrs)
  from w),2) pct_all_hrs,
  median(hrs) med_hrs, median(hrs_per_active_day) med_hrs_per_day, median(active_days) med_days from bucket group by 1
  order by 1""",
)
tot = con.execute("select count(*), sum(hrs) from bucket").fetchone()
top = con.execute("select count(*), sum(hrs) from top").fetchone()
assert tot[0] == top[0] and abs(tot[1] - top[1]) < 1e-6 and seg.watchers.sum() == top[0]
show(
    "bucket_x_platform",
    "select bucket, main_platform, count(*) watchers, sum(hrs) hrs from bucket group by 1,2 order by 1,4 desc",
)
show(
    "anomaly_reasons",
    """select bucket, f_avg16, f_day24, f_overlap, f_clip_loop, f_burst, f_anon_embed, count(*) n, sum(hrs) hrs
  from bucket
  where bucket='c_anomalous' group by all order by hrs desc""",
)
show(
    "anomaly_by_platform",
    """select main_platform, count(*) top1_n, count(*) filter(bucket='c_anomalous') anom_n,
  round(100.0*count(*) filter(bucket='c_anomalous')/count(*),1) anom_pct, round(100*sum(hrs)
  filter(bucket='c_anomalous')/sum(hrs),1) anom_hrs_pct from bucket group by 1 order by 2 desc""",
)
show(
    "channel_loop_by_platform",
    "select main_platform, count(*) n, sum(hrs) hrs, median(hrs) from bucket where f_channel_loop group by 1 "
    "order by 2 desc",
)
show(
    "top1_distribution",
    """select quantile_cont(hrs,[.5,.9,.99,1]) hrs_q, quantile_cont(hrs_per_active_day,[.5,.9,.99,1]) hpd_q,
  quantile_cont(max_day_h,[.5,.9,.99,1]) maxday_q, quantile_cont(overlap_ratio,[.5,.9,.99,1]) overlap_q,
  quantile_cont(peak_conc,[.5,.9,.99,1]) peak_q from bucket""",
)

# --- sensitivity: all watchers, platform hours / watchers, with variants of the excluded set
con.execute("CREATE OR REPLACE TABLE excl_c AS SELECT wid FROM bucket WHERE bucket='c_anomalous'")
con.execute(
    "CREATE OR REPLACE TABLE excl_cd AS SELECT wid FROM bucket WHERE bucket IN ('c_anomalous','d_web_anonymous')"
)
con.execute("CREATE OR REPLACE TABLE excl_top AS SELECT wid FROM top")
for v, ex in [("all", None), ("excl_c", "excl_c"), ("excl_c_and_d", "excl_cd"), ("excl_whole_top1", "excl_top")]:
    anti = f"WHERE wid NOT IN (SELECT wid FROM {ex})" if ex else ""
    con.execute(f"CREATE OR REPLACE TABLE s_{v} AS SELECT * FROM clean {anti}")
    # note: excluding by wid anti-join is fine at ~100k ids
parts = " UNION ALL ".join(
    f"""select '{v}' variant, platform, sum(dur)/3600 hrs, count(*) plays, count(distinct wid) watchers,
   sum(dur)/3600/count(distinct wid) hrs_per_watcher, 100*sum(dur)/sum(sum(dur)) over () share_hrs from s_{v}
  group by platform""" for v in ["all", "excl_c", "excl_c_and_d", "excl_whole_top1"]
)
sens = show("sensitivity_platform", f"select * from ({parts}) order by variant, hrs desc")
show(
    "sensitivity_rank",
    """select variant, platform, rank() over (partition by variant order by hrs desc) rank_hrs,
  rank() over (partition by variant order by hrs_per_watcher desc) rank_hrs_per_watcher from sens
  order by 1,3""".replace("from sens", "from read_csv('reports/top1pct/sensitivity_platform.csv')"),
)
conc = []
for v in ["all", "excl_c", "excl_c_and_d"]:
    r = con.execute(
        f"""with w as (select wid, sum(dur) h from s_{v} group by wid), n as (select count(*) n, sum(h) t from w),
      t as (select h from w order by h desc limit (select ceil(n*0.01)::int from n)),
      t5 as (select h from w order by h desc limit (select ceil(n*0.05)::int from n))
      select '{v}', (select n from n), (select sum(h) from t)/(select t from n), (select sum(h) from t5)/(select t
  from n), (select t/3600 from n)"""
    ).fetchone()
    conc.append(r)
import pandas as pd

c = pd.DataFrame(conc, columns=["variant", "watchers", "top1_share", "top5_share", "total_hrs"])
c.to_csv(OUT / "sensitivity_concentration.csv", index=False)
print("\n== sensitivity_concentration (top1% re-drawn within each population)\n", c.round(4).to_string(index=False))
