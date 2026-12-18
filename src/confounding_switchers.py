"""How much within-watcher variation exists? Decides which watcher-FE models are identified.
Run after confounding_audit.py."""

import duckdb

c = duckdb.connect("cache/confounding.duckdb", read_only=True)
c.execute("SET memory_limit='5GB'")
r = c.execute(
    """WITH w AS (SELECT wid, count(*) n, count(DISTINCT is_login) nl, count(DISTINCT has_ad) na FROM clean GROUP BY 1)
SELECT count(*) watchers, count(*) FILTER (n>=2) multi_play, count(*) FILTER (nl=2) login_switchers, count(*)
  FILTER (na=2) ad_switchers,
       sum(n) FILTER (na=2) plays_of_ad_switchers FROM w"""
).df()
r.to_csv("reports/confounding/watcher_switchers.csv", index=False)
print(r.T)
assert r.login_switchers[0] == 0  # login effect is not identified by watcher FE
