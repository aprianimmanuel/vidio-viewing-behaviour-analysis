"""Data quality report on the Parquet dataset -> stdout + reports/quality_report.md"""

import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect()
con.execute("SET memory_limit='4GB'; SET temp_directory=?", [str(ROOT / "data" / "duck_tmp")])
con.execute(f"CREATE VIEW p AS SELECT * FROM read_parquet('{ROOT}/data/parquet/*/*.parquet', hive_partitioning=true)")

out: list[str] = []


def section(title, sql, fmt="df"):
    t = time.time()
    df = con.execute(sql).df()
    out.append(f"## {title}\n\n{df.to_markdown(index=False)}\n")  # to_markdown needs tabulate
    print(out[-1], f"({time.time()-t:.0f}s)\n", flush=True)


cols = [r[0] for r in con.execute("DESCRIBE p").fetchall() if r[0] != "play_date"]
total = con.execute("SELECT count(*) FROM p").fetchone()[0]
section("Row count", "SELECT count(*) AS rows FROM p")
section(
    "Null rate per column (%)",
    "SELECT * FROM (UNPIVOT (SELECT "
    + ", ".join(f'round(100.0*(count(*)-count("{c}"))/count(*),3) AS "{c}"' for c in cols)
    + " FROM p) ON COLUMNS(*) INTO NAME column_name VALUE null_pct) ORDER BY null_pct DESC",
)
section(
    "Duplicate hash_play_id",
    """SELECT count(*) AS dup_ids, coalesce(sum(n),0) AS rows_in_dup_ids, coalesce(sum(n-1),0) AS extra_rows
  FROM (SELECT count(*) n FROM p WHERE hash_play_id IS NOT NULL GROUP BY hash_play_id HAVING n>1)""",
)
section(
    "end_time < play_time",
    "SELECT count(*) AS rows, round(100.0*count(*)/(SELECT count(*) FROM p),4) AS pct FROM p "
    "WHERE end_time < play_time",
)
section(
    "play_duration vs (end_time - play_time) seconds",
    """SELECT count(*) AS rows_compared,
  round(100.0*avg((abs(d)<=2)::int),2) AS pct_within_2s, round(100.0*avg((d>2)::int),2) AS pct_duration_longer,
  round(100.0*avg((d<-2)::int),2) AS pct_duration_shorter, round(median(d),2) AS median_diff, quantile_cont(d,0.01)
  AS p01_diff, quantile_cont(d,0.99) AS p99_diff
  FROM (SELECT play_duration - epoch(end_time - play_time) AS d FROM p WHERE play_duration IS NOT NULL
  AND end_time IS NOT NULL AND play_time IS NOT NULL)""",
)
section(
    "Date range",
    "SELECT min(play_time) AS min_play, max(play_time) AS max_play, min(end_time) AS min_end, max(end_time) "
    "AS max_end, count(DISTINCT play_date) AS days FROM p",
)
section("Rows per play_date", "SELECT play_date, count(*) AS rows FROM p GROUP BY 1 ORDER BY 1")
section(
    "play_duration outliers (seconds)",
    """SELECT min(play_duration) AS min, quantile_cont(play_duration,0.5) AS p50, quantile_cont(play_duration,0.99)
  AS p99,
  quantile_cont(play_duration,0.999) AS p999, max(play_duration) AS max, count(*) FILTER (play_duration<0) AS negative,
  count(*) FILTER (play_duration=0) AS zero,
  count(*) FILTER (play_duration>86400) AS over_24h, count(*) FILTER (play_duration>6*3600) AS over_6h,
  count(*) FILTER (play_duration > (SELECT
  quantile_cont(play_duration,0.75)+3*(quantile_cont(play_duration,0.75)-quantile_cont(play_duration,0.25)) FROM p))
  AS beyond_q3_plus_3iqr FROM p""",
)
for c in ("platform", "content_type", "playback_location"):
    section(
        f"Distinct values: {c}",
        f"""SELECT {c} AS value, count(*) AS rows, round(100.0*count(*)/{total},3) AS pct FROM p GROUP BY 1
  ORDER BY 2 DESC""",
    )

(ROOT / "reports").mkdir(exist_ok=True)
(ROOT / "reports" / "quality_report.md").write_text("# Data quality report\n\n" + "\n".join(out))
