# Confounding audit: login, ads, buffering

Base: 23,559,900 plays (notebook 1 rules: latest end_time per hash_play_id, drop end<play, drop >24h, keep zeros; reproduced exactly). DuckDB, 5 GB cap. Columns: is_login, has_ad, is_premium, completed, buffer_duration (seconds), play_duration (seconds), platform, playback_location (embed/direct), content_type.
Standardization = direct standardization to the overall stratum mix over platform x location x content_type, using strata with n>=1,000 in both groups. Coverage 99.3% (login), 93.0% (ads).

## A. Before vs after
| Test | Metric | Raw (Y vs N) | Raw ratio | Standardized (Y vs N) | Std ratio |
|---|---|---|---|---|---|
| Login | mean min/play | 14.54 vs 4.88 | 2.98x | 7.28 vs 7.16 | 1.02x |
| Login | median s | 120 vs 30 | 4.00x | 37 vs 40 | 0.93x |
| Login | zero-duration rate | 11.8% vs 27.0% | 0.44x | 23.3% vs 23.6% | 0.99x |
| Login (+has_ad control) | mean min | 14.54 vs 4.88 | 2.98x | 7.21 vs 7.13 | 1.01x |
| Ad | mean min/play | 5.22 vs 13.16 | 0.40x | 6.31 vs 6.60 | 0.96x |
| Ad | median s | 33 vs 60 | 0.55x | 42 vs 43 | 0.98x |
| Ad | zero-duration rate | 25.8% vs 16.4% | 1.57x | 23.3% vs 17.9% | 1.30x |
| Ad (+is_login control) | mean min | 5.22 vs 13.16 | 0.40x | 6.31 vs 6.41 | 0.98x |

## B. Buffering (VOD + catchup only: `completed` is null for all livestream)
Baseline reproduced: no buffering 20.4%, >30s 35.9%. Standardized to bucket x content: 24.8% vs 25.1% (+0.3pp). Any buffering vs none: +0.8pp (bucket x content), -2.6pp on VOD plays with duration>0.
Chart: `figures/buffering_by_duration.png`. Code: `src/confounding_charts.py`.

## C. Regression and fixed-effects models (`src/confounding_fe.py`, output `reports/confounding/fe_results.csv`)
Own numpy FE-OLS (validated on synthetic data), watcher-clustered SEs, linear probability for binary outcomes. Controls: platform x embed/direct x content, hour of day (WIB) interacted with strata, date, and for the watcher models a watcher FE (watchers with >=2 plays).
Watcher-FE fits hit the pass cap at the default tolerance, so they were re-run with 300-600 passes (`FE_MAXIT`): coefficients agree to 3 significant figures.

**Login: watcher FE is not identified.** 0 of 10,277,567 watchers appear both logged in and logged out (`watcher_switchers.csv`).
| Model | mean min | log(1+sec) | zero rate |
|---|---|---|---|
| none | +9.66 (0.16) | +1.72 | -15.2 pp |
| strata FE | -0.40 (0.85, n.s.) | +0.049 (0.020) | -0.10 pp (n.s.) |
| + hour x strata + date | -0.41 (0.84, n.s.) | +0.050 (0.020) | -0.09 pp (n.s.) |
| + has_ad | -0.41 (0.84, n.s.) | +0.050 (0.020) | -0.10 pp (n.s.) |
| same, each watcher weighted once | +1.49 (0.05) | +0.183 (0.004) | -0.79 pp |

**Ads: watcher FE identified** (529,528 watchers see both ad and no-ad plays).
| Model | mean min | log(1+sec) | zero rate |
|---|---|---|---|
| none | -7.95 | -1.109 | +9.4 pp |
| strata FE | +0.24 (0.50, n.s.) | +0.006 (n.s.) | +2.9 pp |
| + hour, date, login | +0.21 (0.47, n.s.) | -0.009 (n.s.) | +2.9 pp |
| same, watchers >=2 plays | +0.32 (0.53, n.s.) | +0.023 (n.s.) | +2.4 pp |
| + watcher FE | -0.31 (0.09) | -0.082 (0.005) | +2.7 pp |

**Buffering: completion, coefficient on "any buffering" (pp)**
| Model | all VOD+catchup | VOD, duration>0 |
|---|---|---|
| none | +6.1 | -0.6 |
| 6 duration buckets x content | +1.4 | -2.4 |
| fine log-duration bins x content | -1.0 | -1.5 |
| + strata x hour + date | -0.9 | -2.2 |
| same, watchers >=2 plays | -1.2 | -2.9 |
| + watcher FE | -0.5 | -2.1 |
Buffering >30 s: -1.9 pp (all) and -2.3 pp (VOD, duration>0) with watcher FE; all intermediate models also negative.

Caveats: duration is partly an outcome of buffering and completion, so controlling for it is a bad-control risk. The sign of the buffering coefficient depends on how finely duration is controlled. Watcher FE removes stable viewer traits, not time-varying ones (mood, network, content).
