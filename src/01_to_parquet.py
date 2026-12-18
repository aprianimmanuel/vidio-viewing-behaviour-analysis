"""Stream the gz CSV into hive-partitioned Parquet (play_date=YYYY-MM-DD). Usage: 01_to_parquet.py [limit_rows]"""

import shutil
import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SRC = next(ROOT.glob("part-*.csv.gz"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
OUT = ROOT / "data" / ("parquet_sample" if limit else "parquet")
TMP = OUT.with_name(OUT.name + ".tmp")

TS = {"play_time", "end_time"}
BOOL = {"is_login", "completed", "has_ad", "autoplay", "is_premium"}
NUM = {"average_bitrate", "total_bytes", "buffer_duration", "play_duration"}

if (
    OUT.exists()
):  # shortcut: all-or-nothing (atomic rename), no per-partition resume; re-reading the gz is single-threaded anyway
    sys.exit(f"{OUT} already complete, skipping (delete it to redo)")
shutil.rmtree(TMP, ignore_errors=True)

con = duckdb.connect()
con.execute(
    "SET threads=4; SET memory_limit='5GB'; SET preserve_insertion_order=false; SET temp_directory=?",
    [str(ROOT / "data" / "duck_tmp")],
)
cols = (
    "hash_content_id,hash_play_id,hash_visit_id,hash_watcher_id,hash_film_id,hash_event_id,is_login,"
    "playback_location,platform,play_time,end_time,referrer,average_bitrate,bitrate_range,total_bytes,"
    "buffer_duration,referrer_group,completed,utm_source,utm_medium,utm_campaign,player_name,has_ad,"
    "flash_version,os_name,os_version,browser_name,browser_version,app_name,autoplay,is_premium,"
    "app_version,city,play_duration,content_type,stream_type,title,category_name,film_title,season_name,"
    "genre_name"
).split(",")
# explicit schema: sniffing fails on this file (~0.01% rows have stray \" / extra fields); such rows are dropped and
# kept in reject_errors
rd = (
    f"read_csv('{SRC}', header=true, skip=0, columns={{{', '.join(f"'{c}': 'VARCHAR'" for c in cols)}}}, "
    "delim=',', quote='\"', escape='\"', nullstr='', strict_mode=false, ignore_errors=true, "
    "store_rejects=true, rejects_limit=0)"
)


def expr(c):  # try_cast: unparseable values become NULL (counted later by quality checks as nulls)
    t = "TIMESTAMP" if c in TS else "BOOLEAN" if c in BOOL else "DOUBLE" if c in NUM else None
    return f'try_cast("{c}" AS {t}) AS "{c}"' if t else f'"{c}"'


sel = ", ".join(map(expr, cols))
t0 = time.time()
con.execute(f"""COPY (SELECT {sel}, CAST(try_cast(play_time AS TIMESTAMP) AS DATE) AS play_date
                      FROM {rd} {f'LIMIT {limit}' if limit else ''})
                TO '{TMP}' (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (play_date), ROW_GROUP_SIZE 100000)""")
TMP.rename(OUT)
shutil.rmtree(ROOT / "data" / "duck_tmp", ignore_errors=True)
rej = con.execute("SELECT count(DISTINCT (file_id, line)) FROM reject_errors").fetchone()[0]
print(f"rejected malformed rows={rej}")
n = con.execute(f"SELECT count(*) FROM read_parquet('{OUT}/*/*.parquet', hive_partitioning=true)").fetchone()[0]
print(f"parquet rows={n} runtime={time.time()-t0:.0f}s")
