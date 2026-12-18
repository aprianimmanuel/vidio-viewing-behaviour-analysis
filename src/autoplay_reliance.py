"""Autoplay reliance vs organic intent by platform. Run from project root. Q4 cleaning rules, 5GB DuckDB."""

from pathlib import Path

import duckdb

RAW = "read_parquet('data/parquet/*/*.parquet', hive_partitioning=true)"
OUT = Path("reports/autoplay")
OUT.mkdir(parents=True, exist_ok=True)
TMP = Path("data/ap_tmp")
TMP.mkdir(exist_ok=True)
con = duckdb.connect()
con.execute(f"SET memory_limit='5GB'; SET threads=4; SET temp_directory='{TMP}/spill'")
EMPTY = con.execute("SELECT sha256('')").fetchone()[0]
# Q4 rules: dedupe on hash_play_id (longest duration, then earliest), ok = ends after start and <=24h.
# autoplay NULL (livestream) = not autoplay, as in Q4.
con.execute(f"""
CREATE TABLE c AS
SELECT hash_play_id, hash_watcher_id, hash_visit_id, platform, playback_location, autoplay, is_login,
       content_type, play_duration, play_time, end_time,
       hash_watcher_id = '{EMPTY}' AS anon, coalesce(autoplay,false) AS ap
FROM {RAW}
QUALIFY row_number() OVER (PARTITION BY hash_play_id ORDER BY play_duration DESC NULLS LAST, play_time) = 1
""")
con.execute(
    "CREATE VIEW ok AS SELECT * FROM c WHERE play_duration IS NOT NULL AND end_time >= play_time "
    "AND play_duration <= 86400"
)


def q(name, sql):
    df = con.execute(sql).df()
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    return df


print(
    q(
        "recon",
        """SELECT (SELECT count(*) FROM c) deduped, count(*) ok_plays, sum(play_duration)/3600 AS hrs,
  100*sum(play_duration) FILTER (platform='app-android')/sum(play_duration) android_share_pct,
  count(DISTINCT hash_watcher_id) FILTER (NOT anon) watchers FROM ok""",
    ).to_string()
)

# 1. matrix: platform x start type
mat = q(
    "matrix",
    """
WITH t AS (SELECT platform, sum(play_duration) h_all, count(*) p_all FROM ok GROUP BY 1)
SELECT o.platform, CASE WHEN autoplay IS NULL THEN 'null(live)' WHEN autoplay THEN 'autoplay' ELSE 'manual'
  END start_type,
  count(*) plays, 100*count(*)/any_value(p_all) play_share_pct,
  sum(play_duration)/3600 AS hrs, 100*sum(play_duration)/any_value(h_all) hour_share_pct,
  avg(play_duration) mean_s, median(play_duration) median_s,
  100*avg((play_duration=0)::int) zero_pct, 100*avg(is_login::int) login_pct,
  count(DISTINCT hash_watcher_id) FILTER (NOT anon) watchers,
  100*avg((play_duration<10)::int) lt10_pct, 100*avg((play_duration<30)::int) lt30_pct
FROM ok o JOIN t USING(platform) GROUP BY 1,2 ORDER BY 1,2""",
)
print(mat.round(2).to_string())
q(
    "matrix_ap_vs_rest",
    """
SELECT platform, ap,
  count(*) plays, sum(play_duration)/3600 AS hrs, avg(play_duration) mean_s, median(play_duration) median_s,
  100*avg((play_duration=0)::int) zero_pct, 100*avg(is_login::int) login_pct,
  100*avg((play_duration<10)::int) lt10_pct, 100*avg((play_duration<30)::int) lt30_pct,
  count(DISTINCT hash_watcher_id) FILTER (NOT anon) watchers
FROM ok GROUP BY 1,2 ORDER BY 1,2""",
)

# 2. sessions (hash_visit_id): order by play_time
print(
    con.execute(
        "SELECT count(DISTINCT hash_visit_id), count(*) FILTER (hash_visit_id IS NULL OR hash_visit_id=''), count(*) "
        "FROM ok"
    ).fetchall()
)
con.execute("""CREATE TABLE s AS SELECT *,
  row_number() OVER w rn,
  count(*) OVER (PARTITION BY platform, hash_visit_id) n_in_visit,
  bool_or(NOT ap) OVER (PARTITION BY platform, hash_visit_id ORDER BY play_time,
  hash_play_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) prior_nonap,
  bool_or(autoplay IS NOT NULL AND NOT autoplay) OVER (PARTITION BY platform, hash_visit_id ORDER BY play_time,
  hash_play_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) prior_manual,
  lag(end_time) OVER w prev_end, lag(ap) OVER w prev_ap, lag(play_duration) OVER w prev_dur
FROM ok WHERE hash_visit_id IS NOT NULL AND hash_visit_id <> ''
WINDOW w AS (PARTITION BY platform, hash_visit_id ORDER BY play_time, hash_play_id)""")
q(
    "sessions",
    """
WITH v AS (SELECT platform, hash_visit_id, bool_or(ap) has_ap,
    arg_min(CASE WHEN autoplay IS NULL THEN 'live' WHEN autoplay THEN 'autoplay' ELSE 'manual' END, rn) first_type,
    min(rn) FILTER (ap) first_ap_rn,
    bool_or(ap AND (prior_manual IS TRUE)) ap_after_manual,
    bool_or(ap AND (prior_nonap IS TRUE)) ap_after_nonap,
    sum(play_duration) FILTER (ap) ap_s, sum(play_duration) FILTER (NOT ap) org_s, count(*) n
  FROM s GROUP BY 1,2)
SELECT platform, count(*) visits, count(*) FILTER (has_ap) visits_with_ap,
  100*count(*) FILTER (has_ap)/count(*) pct_visits_with_ap,
  100*count(*) FILTER (has_ap AND first_type='autoplay')/count(*) FILTER (has_ap) pct_ap_visits_start_as_autoplay,
  100*count(*) FILTER (has_ap AND first_type='manual')/count(*) FILTER (has_ap) pct_ap_visits_start_manual,
  100*count(*) FILTER (has_ap AND first_type='live')/count(*) FILTER (has_ap) pct_ap_visits_start_live,
  100*count(*) FILTER (has_ap AND ap_after_manual)/count(*) FILTER (has_ap) pct_ap_visits_preceded_by_manual_any,
  100*count(*) FILTER (has_ap AND ap_after_nonap AND NOT ap_after_manual)/count(*)
  FILTER (has_ap) pct_preceded_by_live_only,
  100*count(*) FILTER (has_ap AND n=1)/count(*) FILTER (has_ap) pct_ap_visits_single_play,
  100*sum(ap_s) FILTER (has_ap AND first_type='autoplay')/nullif(sum(ap_s)
  FILTER (has_ap),0) pct_ap_secs_in_autoplay_started_visits
FROM v GROUP BY 1 ORDER BY visits_with_ap DESC""",
)
q(
    "ap_chain",
    """
SELECT platform, count(*) ap_plays,
  100*count(*) FILTER (rn=1)/count(*) pct_ap_is_first_in_visit,
  100*count(*) FILTER (rn>1 AND prev_ap IS FALSE)/count(*) pct_ap_follows_manual_play,
  100*count(*) FILTER (rn>1 AND prev_ap IS TRUE)/count(*) pct_ap_follows_autoplay,
  median(date_diff('second', prev_end, play_time)) FILTER (rn>1) median_gap_s_after_prev,
  100*avg((play_duration<10)::int) lt10, 100*avg((play_duration<30)::int) lt30, median(play_duration) med_s,
  100*avg((play_duration<30)::int) FILTER (rn=1) lt30_first, 100*avg((play_duration<30)::int) FILTER (rn>1) lt30_follow,
  median(play_duration) FILTER (rn=1) med_first, median(play_duration) FILTER (rn>1) med_follow
FROM s WHERE ap GROUP BY 1 ORDER BY 2 DESC""",
)
q(
    "manual_dropoff",
    """SELECT platform, count(*) manual_plays, 100*avg((play_duration<10)::int) lt10,
  100*avg((play_duration<30)::int) lt30, median(play_duration) med_s
 FROM ok WHERE autoplay IS FALSE GROUP BY 1 ORDER BY 2 DESC""",
)
# does the previous manual play get extended: visit total secs by type
q(
    "visit_extension",
    """
WITH v AS (SELECT platform, hash_visit_id, sum(play_duration) FILTER (NOT ap) org_s, sum(play_duration)
  FILTER (ap) ap_s, count(*) FILTER (ap) n_ap
  FROM s GROUP BY 1,2 HAVING bool_or(ap) AND bool_or(NOT ap))
SELECT platform, count(*) mixed_visits, avg(org_s)/60 mean_organic_min, avg(ap_s)/60 mean_autoplay_min,
  100*sum(ap_s)/(sum(ap_s)+sum(org_s)) ap_share_of_mixed_visit_time FROM v GROUP BY 1 ORDER BY 2 DESC""",
)

# 3. android vs web-mobile direct, with/without autoplay
q(
    "android_vs_webmobile",
    """
WITH b AS (SELECT * FROM ok WHERE platform='app-android' OR (platform='web-mobile' AND playback_location='direct')),
 sc AS (SELECT 'with autoplay' scen, * FROM b UNION ALL SELECT 'without autoplay', * FROM b WHERE NOT ap),
 g AS (SELECT scen, platform, sum(play_duration)/3600 AS hrs, count(*) plays,
   count(DISTINCT hash_watcher_id) FILTER (NOT anon) watchers,
   sum(play_duration) FILTER (NOT anon)/3600 AS hours_known FROM sc GROUP BY 1,2)
SELECT *, 100*hrs/sum(hrs) OVER (PARTITION BY scen) share_of_pair_pct, hours_known/watchers hrs_per_watcher FROM g
  ORDER BY 1,2""",
)
q(
    "rank_all_platforms_no_ap",
    """
SELECT platform, sum(play_duration)/3600 AS hrs_no_ap, 100*sum(play_duration)/sum(sum(play_duration))
  OVER () share_no_ap
FROM ok WHERE NOT ap GROUP BY 1 ORDER BY 2 DESC""",
)
q(
    "rank_all_platforms_with_ap",
    """
SELECT platform, sum(play_duration)/3600 AS hrs, 100*sum(play_duration)/sum(sum(play_duration)) OVER () share
FROM ok GROUP BY 1 ORDER BY 2 DESC""",
)

# 4. what "non-autoplay" is made of: content type x start type
print(
    q(
        "content_x_start",
        """
SELECT platform, content_type, CASE WHEN autoplay IS NULL THEN 'null' WHEN autoplay THEN 'autoplay' ELSE 'manual'
  END start_type,
  count(*) plays, sum(play_duration)/3600 AS hrs, median(play_duration) median_s
FROM ok WHERE platform IN ('app-android','web-mobile','web-desktop') GROUP BY ALL ORDER BY 1,2,3""",
    )
    .round(1)
    .to_string()
)
# Fixed-denominator sensitivity: hours per watcher on the with-autoplay watcher base
print(
    q(
        "fixed_base",
        """
WITH b AS (SELECT * FROM ok WHERE (platform='app-android' OR (platform='web-mobile' AND playback_location='direct'))
  AND NOT anon)
SELECT platform, count(DISTINCT hash_watcher_id) base_watchers,
  sum(play_duration)/3600/count(DISTINCT hash_watcher_id) hpw_with_ap,
  sum(play_duration) FILTER (NOT ap)/3600/count(DISTINCT hash_watcher_id) hpw_no_ap_fixed_base FROM b GROUP BY 1""",
    ).to_string()
)
