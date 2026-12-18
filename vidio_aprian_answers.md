# Vidio data analyst take-home: answers

Dataset: the 30% sample of Vidio plays, 1–16 February 2020 (23,739,266 raw plays, 41 columns).
Files: `vidio_aprian_question_1.ipynb`, `vidio_aprian_question_2.pptx` (and `.pdf`), `vidio_aprian_question_4.ipynb`, `vidio_aprian_question_4.xlsx`, charts in `figures/`, the confounding audit in `reports/confounding_audit.md` with code in `src/confounding_*.py`, and the top-1% triage in `reports/top1pct/` with code in `src/top1pct_*.py`, plus the opportunity sizing in `vidio_aprian_opportunity_sizing.xlsx`, `src/opportunity_sizing.py` and `reports/opportunity_sizing.md`.

---

## Question 1: exploratory data analysis

Notebook: `vidio_aprian_question_1.ipynb` (Jupyter, runs top to bottom, outputs saved).

What it covers, in order:
1. Data overview and the cleaning rules.
2. Volume by day and by hour, weekday vs weekend.
3. Content type and livestream stream type.
4. Categories, titles, films and genres.
5. Login, premium, ads and autoplay.
6. Referrers and playback location (direct vs embed).
7. Bitrate and buffering vs completion.
8. Engagement and how concentrated it is among watchers.

Cleaning rules, stated once at the top of the notebook:
- One row per `hash_play_id`. 53,337 ids repeat, which adds 55,210 extra rows.
- Watch time is `play_duration`. It disagrees with `end_time - play_time` on most rows, so the hours are indicative.
- Plays with `end_time` before `play_time` (0.5%, 0.52% unrounded) and plays over 24 hours (47) are dropped.
- Zero-duration plays (about 24%) stay in the play counts and add nothing to watch time.
- That leaves 23,559,900 plays, 10.28M watcher ids and 2.79M watch hours.
- The timestamps carry no timezone. The hourly pattern only looks like Indonesian prime time if they are UTC, so I converted to WIB (UTC+7). This is an assumption, and every hour-of-day and weekday number depends on it.

---

## Question 2: what the data says (deck storyline)

The deck is `vidio_aprian_question_2.pptx` (19 slides: 13 main, appendix X1 to X6 on slides 14 to 19). This is the storyline, one point per slide, with the chart each slide uses. Point 6 and the buffering note below were re-checked with a confounding audit (see the section after the storyline).

**1. Viewing peaks in the evening.**
At 21:00 WIB the platform averages 121.6k plays a day, against 14.4k at 03:00 (8.4 times). Weekends have 5.4% fewer plays a day than weekdays (1.51M vs 1.60M) but the same watch time, about 184k hours a day.
Weekend gap: p = 0.27 on 2 weekends, so it could be chance.
Chart: `q1_hourly.png`, `q1_daily.png`.

**2. Livestream carries the watch time.**
Livestream is 36.6% of plays and 62.4% of watch hours. A livestream play averages 12.0 minutes, a VOD play 4.0. Of the livestream hours, 98.9% are TV channels. SCTV, Indosiar and RCTI lead.
Chart: `q1_content_type.png`.

**3. Half of all plays are embeds, and they barely register as viewing.**
Embedded plays are 51.1% of plays and 4.6% of watch time (0.63 minutes a play against 13.8). Embeds only occur on web: 79.9% of web-mobile plays and 48.3% of web-desktop plays. News-site referrers (kapanlagi, merdeka, liputan6, dream) send about 9.7M plays at 0.5–0.7 minutes each. My guess is that many are auto-started players. The data cannot confirm that.
Chart: `q1_referrer_location.png`.

**4. Plays and watch time rank platforms differently.**
web-mobile has 58.0% of plays and 16.9% of watch hours. app-android has 24.0% of plays and 49.8% of hours (14.7 minutes a play against 2.1). tv-webos is 99.8% zero-duration, which looks like a tracking gap.
Chart: `q4_share_plays_watchers_hours.png`.

**5. A few watchers carry the hours.**
67.8% of watcher ids appear once. The top 1% of watchers hold 48.5% of watch time, the top 5% hold 83.2% and the top 10% hold 93.2%.
Chart: `q1_engagement.png`.
The top 1% was audited (102,776 IDs, 1.34M hours): only 410 IDs (0.4%) are implausible, but they hold 7.2% of the top-1% hours. See the top-1% triage section, slide 9 and appendix X3 (slide 16).

**6. Logged-in plays last about three times as long, but mostly because of where they happen.**
Logged-in users are 22.6% of plays and 46.5% of hours (14.5 minutes a play against 4.9). 76.8% of plays carry an ad. Within the same platform, embed/direct and content type, the gap is about 1x (see the confounding audit). These are associations: login, ads and platform overlap heavily.
Chart: `q1_flags.png`.

**7. In VOD, the biggest categories by plays are not the biggest by hours.**
Entertainment and News lead plays (4.88M and 4.69M) but produce only 79k and 45k hours. TV Show has 422k hours (40.5% of VOD hours) and Movies 335.5k (32.2%).
Chart: `q1_categories.png`.

**Also worth a slide: buffering.** Completion is 20.4% with no buffering and 35.9% with more than 30 seconds. Longer plays accumulate more buffering, so this is reverse causation, not a benefit of buffering. Holding duration roughly constant the gap is about 0 points, and slightly negative once watcher effects are added (see the confounding audit).

**Also worth a slide: opportunity sizing (slide 12).** Three conservative levers add 4,000 (web-mobile to app-android), 2,814 (Emtek embed quality) and 12,797 (Smart TV) hours a day in the Base case at 100% traffic, each under 2.1% of all hours. Illustrative orders of magnitude, see the opportunity sizing section.

### Confounding audit: login, ads and buffering (deck slides 8 and 10)

Same 23,559,900 cleaned plays. "Controls" means platform x embed/direct x content type, plus hour of day (WIB) and date. Cells under 1,000 plays are directional only. Full tables: `reports/confounding_audit.md` and `reports/confounding/`.

| Question | Raw | After controls | Watcher effect |
|---|---|---|---|
| Login, mean minutes a play (14.5 vs 4.9) | 3.0x | 1.02x (regression: -0.4 min, 95% CI -2.1 to +1.2) | Not possible: 0 of 10.28M watchers are both logged in and logged out |
| Login, each watcher counted once | | +1.5 min (about +20%) | |
| Ads, mean minutes a play (5.2 vs 13.2) | 0.40x | 0.96x (not significant) | Same watcher, ad vs no ad: -0.3 min (CI -0.5 to -0.1), 8% shorter |
| Ads, zero-duration rate | +9.4 pts | +2.9 pts | +2.7 pts |
| Buffering, completion gap (VOD + catchup) | +6.1 pts | +1.4 pts with 6 duration buckets, -1.0 pts with fine bins | -0.5 pts |
| Buffering, VOD with duration above zero | -0.6 pts | -2.2 pts | -2.1 pts |

What the data supports:
- **Login.** Logged-in plays sit on app-android and in livestream and direct VOD. Anonymous plays are mostly short embedded VOD. Once that mix is held fixed the average gap is about zero. Counting each watcher once, logged-in watchers do watch somewhat more (+1.5 min), so a small login association survives, mainly in direct VOD. Whether login causes it or committed viewers simply log in cannot be separated here.
- **Ads.** Ads follow platform and content: web-mobile embedded VOD is 99% ad plays, TV livestreams carry none. Within the same strata ads do not change average duration, but ad plays are about 3 points more often zero-duration. That fits viewers leaving during the pre-roll, or ad-load failures. The flag cannot tell the two apart. There is no content-length column, so "ads track content length" cannot be tested directly.
- **Buffering.** Duration drives both: the share of plays with over 30 seconds of buffering rises from 1.8% (under 1 minute) to 44% (over 60 minutes). Holding duration roughly fixed, buffering shows no benefit and a small negative association. Heavier buffering per minute watched goes with lower completion (5-15 minute VOD plays: 50.7% with none, 13.8% at 5-15 seconds per minute).

Limits:
- The sign of the buffering effect depends on how finely duration is controlled. Duration is partly an outcome of buffering and completion, so controlling for it is imperfect.
- Watcher effects remove stable viewer traits only. They use the 3.3M watchers with 2 or more plays.
- Buffer time has extreme outliers, so seconds per minute are indicative.
- All of this is observational. It supports "association" and "plausible mechanism", not causal claims.

**Closing slide, next steps:**
- Confirm the timestamp timezone with the data owner.
- Report plays and watch time side by side, and treat embeds separately.
- Check the zero-duration rate on tv-webos and iOS with engineering before ranking those platforms.
- Test whether the zero-duration embeds are auto-started players.
- Act on the top-1% audit: drop IDs with 3+ simultaneous streams from reporting, and review the 118 IDs above 24 h a day with engineering (first pass done, see the next section).

### Top-1% watcher triage (deck slide 9, appendix X3 on slide 16)

Same 23,559,900 cleaned plays. Top 1% = the first 102,776 of 10,277,567 watcher ids by watch hours (cut-off 5.6 hours over the 16 days). They hold 1,344,541 hours, 48.5% of the total. Code: `src/top1pct_triage.py`, tables in `reports/top1pct/`, chart `figures/top1_triage.png` (`src/top1pct_chart.py`), deck edit `src/update_deck_top1.py`.

Each id lands in the first bucket it qualifies for, in the order c, d, b, a. Platform is the one with the most hours for that id.

| Bucket | Ids | % of top-1% ids | Hours | % of top-1% hours | % of all hours |
|---|---|---|---|---|---|
| (a) Clean high-engagement (app-android/iOS, or logged-in web) | 60,759 | 59.1% | 691.1k | 51.4% | 24.9% |
| (b) Livestream / shared TV box (tv-android, tv-tizen) | 22,436 | 21.8% | 346.1k | 25.7% | 12.5% |
| (c) Anomalous | 410 | 0.4% | 97.3k | 7.2% | 3.5% |
| (d) Web-anonymous heavy | 19,171 | 18.7% | 210.0k | 15.6% | 7.6% |
| Total | 102,776 | 100% | 1,344.5k | 100% | 48.5% |

An id is anomalous (c) if it trips any of: average above 16 hours per active day (137 ids), above 24 hours in one WIB day (160), over 50% of play time overlapping with 3 or more simultaneous streams (42), never logged in and 100% embed (142), or over 500 plays or zero-duration plays in a day (1). The "one short clip on loop" flag fired for 0 ids. The overlap and 120-second short-clip cut-offs are my judgement calls, the others come from the brief. Anomalous ids sit mostly on app-android (83 ids, 65.4k hours) and tv-android (154 ids, 29.4k hours), only 34 on web-mobile.

Three findings:
1. **One app-android id holds 60,039 hours, 2.2% of all hours.** 150k plays over 4,914 contents, never logged in, up to 433 streams at once, 4,724 hours on its busiest day. It is a bot, proxy or collapsed id, and it is 62% of the anomalous bucket's hours. The next four anomalies are tv-android ids with 1.3k to 2.4k hours and 23 to 37 simultaneous streams, which looks like one id shared across many boxes.
2. **118 ids log more than 24 hours in a day without heavy timestamp overlap** (10.1k hours; median overlap 0%, and 90 of the 118 have none at all). Their `play_duration` totals more than a day while the `[play_time, end_time]` windows do not stack up. This fits the known duration-versus-timestamp mismatch and is a logging issue, not a viewer.
3. **Looping one live channel is common and not suspicious by itself.** 12,770 ids (12% of the pool) put over 95% of their hours on one live channel, on every platform. I kept them as normal viewers. Separately, 18.7% of the pool is web-anonymous and cookie-based, so those ids may be several people or sessions.

Sensitivity of the Q4 ranking (all watchers, anomalous ids removed):

| Variant | app-android share of hours | tv-android hrs per watcher | Top-1% share | Hours ranking |
|---|---|---|---|---|
| Baseline | 49.96% | 4.84 | 48.5% | app-android, web-mobile, tv-android, web-desktop |
| Excluding (c) | 49.33% | 4.49 | 46.7% | app-android, web-mobile, web-desktop, tv-android |
| Excluding (c) and (d) | 53.5% | 4.49 | 46.2% | same as baseline |

- app-android stays first on hours in every variant, and its share moves by less than 1 point when only (c) is removed.
- tv-android and web-desktop swap ranks 3 and 4 when (c) is removed. They are within about 1 point of each other, so treat them as tied. tv-android stays first per watcher.
- The top-1% concentration is real: 48.5% falls only to 46.7% without the anomalous ids.
- Extreme case, dropping the whole top 1%: app-android is still first (47.4%), and tv-android falls to 1.1 hours per watcher. The TV intensity comes from the heavy tail.

Base note: the triage uses 2.77M hours (`reports/top1pct/sensitivity_concentration.csv`), the cleaned total is 2.79M (`reports/autoplay/recon.csv`), 0.76% lower. That difference is behind 49.8% (deck, cleaned base) vs 50.0% (triage baseline) and 4.9 vs 4.84 hours per tv-android watcher.

Limits: one id drives most of the anomalous hours (without it, bucket c is 2.8% of top-1% hours). Concurrency uses the timestamps and hours use `play_duration`, and these disagree on many plays. The window is 16 days, WIB is an assumption, and counts are from a 30% sample.

### Opportunity sizing (deck slide 12)

Three conservative levers, sized as incremental watch hours per day at 100% traffic. *Illustrative orders of magnitude: assumes uniform 30% sampling, ignores seasonality / COVID-era shifts (Feb 2020). 15 full WIB days, Feb 2-16; yearly = per day x 365.* Numbers come from `vidio_aprian_opportunity_sizing.xlsx` (Summary sheet; every input and formula is on the Assumptions and lever tabs). Code: `src/opportunity_sizing.py`, notes in `reports/opportunity_sizing.md`, deck edit `src/update_deck_opportunity.py`.

| Lever | Key assumption | Low hrs/day | Base hrs/day | High hrs/day | Base per year (% of all hours) | Key risk |
|---|---|---|---|---|---|---|
| 1. Direct web-mobile to app-android | 2 / 5 / 10% of direct watchers move, realising 25 / 37.5 / 50% of the hours-per-watcher gap | 1,067 | 4,000 | 10,667 | 1.46M (0.65%) | Self-selection: movers are likely already heavier; association, not causal |
| 2. Emtek embed quality | 1 / 3 / 5% of non-3-min plays shift to 3+ min, at 25 / 50 / 75% realisation | 469 | 2,814 | 7,036 | 1.03M (0.46%) | Embeds may be auto-started; shift and realisation are assumed |
| 3. Smart TV growth (tv-android, tv-tizen) | Active TV watchers +10 / 25 / 50%; new viewers watch 50% of today's hours per watcher | 5,119 | 12,797 | 25,594 | 4.67M (2.09%) | New viewers lighter than the heavy tail; not a lower bound |

Observed inputs (30% sample, 15 full WIB days):
- Lever 1: 911,348 direct, non-embed, non-zero-duration web-mobile watchers at 0.40 h each, against 1.45 h per app-android watcher (robust, without the 410 anomalous ids; 1.52 h raw). Gap 1.05 h.
- Lever 2: 9,700,848 plays from kapanlagi, merdeka, liputan6 and dream. 27% last 0 s, 9% under 10 s, 41% 10 to 60 s, 21% 1 to 3 min and 1% reach 3+ min (mean 5.8 min there).
- Lever 3: tv-android 73,897 watchers at 5.3 h, tv-tizen 20,349 at 3.3 h (watchers with duration above 0; the Q4 figures of ~82k and ~22k, 4.9 and 3.1 h, count all plays and 16 days). tv-webos is not sized: 99.8% of its plays have zero duration, so tracking must be fixed first.

Hours per watcher depend on the population: slide 11 counts all watchers (app-android 1.41, tv-android 4.9); the sizing counts watchers with non-zero duration (direct app-android 1.45 robust or 1.52 raw, tv-android 5.3). Emtek (kapanlagi, merdeka, liputan6, dream) is outside knowledge, not in the data.

Caveats:
- Self-selection: watchers who would move to the app are probably already heavier, so the gap is an association. The 25-50% realisation only partly discounts this. Lever 1 falls to about 245 hrs/day Base if only web-mobile watchers active on 2+ days count (cookie ids overstate people, but that cut favours loyal users).
- Lever 3 is not a lower bound: the ex-global-top-1% cross-check gives about 1.2-1.3 h per TV watcher, roughly half the headline figure, so the 50% factor is not conservative.
- Realisation and shift shares are chosen assumptions, not measured. Embed plays may be auto-started, so a short play can reflect page design, not weak intent. Shifted plays are assumed incremental.
- Projection to 100% is sample / 0.30 and assumes uniform sampling. 15 days is one short window.
- The levers overlap (a web-mobile viewer may arrive via an Emtek embed), so do not add them. No costs, funnels or product feasibility are modelled. These are bounds under stated assumptions, not forecasts.

---

## Question 3: tools

### 3a. What I used
- **Python 3.12** with **uv** for the environment (`pyproject.toml` and `uv.lock` pin the versions).
- **DuckDB** for all heavy work, in SQL.
- **Parquet** (zstd compressed, one partition per day) as the working format.
- **pandas** and **matplotlib** for the small aggregated results and the charts.
- **Jupyter** notebooks, executed end to end with `nbconvert`.
- **openpyxl** for the Excel results and **ruff** for code formatting.

### 3b. Why, and what it gave me
The raw file is a 5 GB gzipped CSV. I estimate it expands to 25–40 GB of CSV, and the machine had about 6–9 GB of free RAM. Loading it with pandas would not have fit.

- **DuckDB streams the file and caps its own memory.** It converted the full CSV to Parquet in about 160 seconds with a 5 GB memory limit and 4 threads. My first attempt with a 4 GB limit ran out of memory while writing 16 day-partitions at once, so the limit and thread count matter on a machine this size.
- **Parquet is smaller and columnar.** The result is 3.8 GB in 16 daily files, and a query reads only the columns it names. The CSV can be read again only by decompressing it from the start on one thread.
- **SQL does the aggregation, pandas only plots.** Every query returns a small table, so the notebooks stay light. Q4 runs cold in about 5 minutes.
- **The work is repeatable.** The environment is pinned, the notebooks run top to bottom, and I checked row counts, key numbers and charts against independent queries on the raw Parquet.

The cost: Parquet and the cleaned cache are large (about 3.8 GB and 3.4 GB), so the notebooks cannot be re-run without that data. A reviewer would have to rebuild it from the original CSV.

---

## Question 4: which platform do users keenly watch on?

**Answer: the Android app (`app-android`).**

### What "keenly" means here
People choose it and spend time on it. So the decision rests on watch time and on engaged, loyal watchers, not on raw play counts. Plays are shown only to explain why they mislead.

### Why plays give the wrong answer
By plays and unique watchers, web-mobile wins: 58% of plays and 81% of watchers. But 80% of its plays are embeds on partner sites, and 28% last zero seconds. Its median play lasts 26 seconds. Many of those plays are probably exposures, not chosen viewing. That is my inference. The data does not record intent.

### The evidence for app-android
1. **It has half of all watch time.** 50% of watch hours (1.39M hours) from 24% of plays. web-mobile has 17% of hours.
2. **Each watcher spends far more time there.** 1.41 hours per watcher against 0.057 on web-mobile (25 times). The median play lasts 120 seconds against 26, and 6% of plays have zero duration against 28%.
3. **It is where the committed watchers are.** 53% of engaged watchers (at least 1 hour over the 16 days) have app-android as their main platform. It accounts for 57% of the watchers who are both loyal (over 80% of their plays on one platform) and engaged. Loyalty alone does not separate platforms, since 99.8% of watchers only ever use one platform.
4. **The ranking holds under every variant I tried.** app-android is first by watch time in all 8 variants (and still first, at 49.3%, with the 410 anomalous top-1% ids removed, see the top-1% triage section): main filter, no filter, excluding embeds, excluding autoplay, excluding zero-duration plays, all three exclusions together, logged-in watchers only, and known watcher ids only. Its share never drops below 35%. With embeds, autoplay and zero-duration plays all removed, app-android has 38% of watch time and web-mobile 19%.

### All platforms side by side (share of plays and of watch hours)

| Platform | Plays | Watch hours |
|---|---|---|
| web-mobile | 58.0% | 16.9% |
| app-android | 24.0% | 49.8% |
| web-desktop | 9.7% | 14.2% |
| tv-android | 5.5% | 14.6% |
| app-ios | 1.7% | 2.1% |
| tv-tizen | 1.0% | 2.4% |
| tv-webos | 0.1% | 0.0% |

### What could change the picture
- **TV platforms are more intense per watcher.** tv-android averages 4.9 hours per watcher and tv-tizen 3.1. Their bases are small (about 82k and 22k watchers), so they do not beat app-android in total. A TV-specific follow-up is worth doing.
- **tv-webos cannot be ranked.** It records almost no duration.
- **Watcher ids on web are probably cookie-based.** 73% of web-mobile watchers have a single play, against 33% on app-android. That inflates web's unique-watcher count. The headline uses watch time, which does not depend on id quality.
- **Autoplay helps app-android.** It makes up 27% of its plays and 49% of its hours. Without it app-android still ranks first, with 35.4% of watch time against 23.5% for web-mobile (direct-only pair: 66% against 34%). Autoplay plays are not empty: the median lasts 517 seconds and 74% run 30 seconds or more. What the log cannot show is whether users would have clicked without autoplay. The flag is null for livestreams, so most non-autoplay app-android plays are live TV, not manual clicks, and 92% of app-android visits that contain autoplay start with it. Confirm the flag definition with engineering. See `reports/autoplay/`.
- **Only 8% of watchers ever log in.** The logged-in view is directional only.
- **`play_duration` often disagrees with `end_time - play_time`.** Treat the absolute hours as indicative. The ranking is the claim.
- **The window is 16 days** in February 2020, two of them partial, so seasonality cannot be assessed.

Supporting files: `vidio_aprian_question_4.ipynb` (the full analysis and robustness checks), `vidio_aprian_question_4.xlsx` (16 summary sheets) and `figures/q4_*.png`.
