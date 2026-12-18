# Opportunity sizing: 3 levers (Low / Base / High)

Window: 15 full WIB days (2020-02-02 to 2020-02-16); 30% sample. Incremental watch hours per day at 100% traffic, *illustrative orders of magnitude: assumes uniform 30% sampling, ignores seasonality / COVID-era shifts (Feb 2020)*.

| Lever | Observed baseline (sample, 15d) | Low hrs/day | Base hrs/day | High hrs/day | Annualised Base hrs/yr | Base % of all-platform hours | Key risk |
|---|---|---|---|---|---|---|---|
| 1. Direct web-mobile -> app-android migration | Direct web-mobile watchers 911,348 at 0.40 h each vs app-android (robust) 1.45 h | 1,067 | 4,000 | 10,667 | 1,460,084 | 0.65% | Self-selection: movers are likely already heavier; gap is association, not causal. Cookie ids overstate people. |
| 2. Emtek partner embed quality | 9,700,848 plays; 27% are 0 s, 1% reach 3+ min (mean 5.8 min) | 469 | 2,814 | 7,036 | 1,027,189 | 0.46% | Embed plays may be auto-started; shifting intent may be unattainable. Shift/realisation are assumed, not measured. |
| 3. Smart TV growth (tv-android + tv-tizen) | tv-android 73,897 watchers at 5.3 h; tv-tizen 20,349 at 3.3 h | 5,119 | 12,797 | 25,594 | 4,670,907 | 2.09% | New TV users are lighter than the heavy tail (see ex-global-top-1% cross-check). tv-webos not sized (tracking broken). |

Full formulas: vidio_aprian_opportunity_sizing.xlsx (Assumptions + one tab per lever).

## Caveats

- Self-selection: watchers who would move from web to the app are probably already heavier or more committed; the app-android vs web gap is an association, not a causal effect. Realisation (25-50%) only partly discounts this.
- Cookie-based web ids overstate 'people' (most web ids are single-play) and understate per-person hours; the >=2 active day sensitivity shrinks this but is itself biased towards loyal users.
- app-android hrs/watcher is inflated by a heavy tail and anomalous ids (one id holds ~60k hours); the headline excludes the 410 ids in excl_c, the raw variant is shown beside it.
- Only 15 days of data (Feb 2-16, 2020 WIB), one short window; no seasonality, no COVID-era behaviour change; Feb 1 (partial WIB day) is excluded.
- WIB date = UTC+7 on play_time. play_duration is the player-reported watch time and need not match end_time - play_time; all hours use play_duration (<=24h).
- Projection to 100% traffic = sample / 0.30 and annualisation = per-day x 365: illustrative orders of magnitude assuming uniform 30% sampling (unverified; watcher counts do not scale linearly if sampling is by play).
- Embed plays are often auto-started on partner pages: a short play may reflect page design, not weak intent, so shifting 1-5% of non-3 min plays into 3+ min sessions may be unattainable. Shifted plays are assumed incremental (no cannibalisation of app/web viewing). App deep-links are an unmodelled option.
- Smart TV: new cohorts are assumed to watch at 50% of current hrs/watcher; the current figure is driven by a heavy tail (ex-global-top-1% cross-check is ~1.2-1.3 h/watcher; the headline 50% factor is therefore NOT a lower bound). tv-webos is NOT sized: ~99.8% of plays have zero duration, so tracking must be fixed first.
- Levers overlap (a web-mobile viewer may also arrive via an Emtek embed) and are not additive; no costs, conversion funnels or product feasibility are modelled.
