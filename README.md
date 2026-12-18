# Vidio viewing behaviour analysis

A data analyst take-home exercise on a 30% sample of Vidio play logs (23.74M raw plays, 1–16 February 2020, 41 columns). The question: how do people watch, and which platform do they keenly watch on?

**Short answer:** the Android app. It holds 49.8% of watch hours from 24.0% of plays, and the ranking survives every robustness check I ran. Web-mobile wins on plays and watchers, but half of all plays are web embeds that account for 4.6% of watch time.

The data is not in this repo. All numbers come from a single 30% sample over a 16-day window, with raw timestamps assumed to be UTC and converted to WIB. Treat absolute hours as indicative; the rankings are the claim.

## Findings

- 23.74M raw plays clean down to 23.56M (55.2k duplicate log entries, 0.5% with end time before start time, 47 sessions over 24 hours).
- Viewing peaks at 21:00 WIB, 8.4× the 03:00 level. Weekend plays are 5.4% lower, but that dip could be chance (p = 0.27).
- Livestreams carry 62.4% of watch hours from 36.6% of plays.
- The top 1% of watchers hold 48.5% of watch time. 410 implausible IDs hold 7.2% of the top-1% hours, and the platform ranking holds without them.
- The login and buffering gaps shrink or flip once platform mix and play duration are controlled. These are associations, not causal effects.
- Three growth levers are sized as illustrative orders of magnitude, each under 2.1% of hours: web-mobile to Android app, news-embed quality, and smart TV growth.

## Repository map

| Path | Contents |
|---|---|
| `vidio_aprian_question_1.ipynb` | Exploratory analysis: volume, content, referrers, login, ads, buffering, engagement. |
| `vidio_aprian_question_4.ipynb` | Platform ranking, robustness checks and caveats. |
| `vidio_aprian_answers.md` | Written answers and the storyline behind the deck. |
| `src/` | Pipeline and analysis scripts: `01_to_parquet.py`, `02_quality_checks.py`, then the confounding, autoplay, top-1% and opportunity-sizing scripts, and the chart code. |
| `tests/` | Unit tests for the shared chart helpers. |
| `figures/` | Charts used in the deck. |
| `reports/` | Markdown notes for the confounding audit, weekday/weekend decomposition, opportunity sizing and data quality. |
| `docs/` | Chart style spec. |

The slide deck and Excel workbooks are built from these scripts and are not tracked.

## Setup

Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

DuckDB streams the 5 GB gzipped CSV into daily Parquet files (zstd) under `data/parquet/`. It takes about 160 seconds with a 5 GB memory limit and 4 threads, and 3.8 GB on disk. A 4 GB limit ran out of memory. Put the gzipped CSV (`part-*.csv.gz`) in the project root, then:

```bash
PYTHONPATH=src .venv/bin/python src/01_to_parquet.py
PYTHONPATH=src .venv/bin/python src/02_quality_checks.py
```

The notebooks then run top to bottom. The Q4 notebook takes about 5 minutes from a cold start and needs about 3.4 GB of cache next to the Parquet files.

## Code quality

```bash
.venv/bin/black --check src tests
.venv/bin/ruff check src tests
.venv/bin/mypy src tests
.venv/bin/pytest -q
```

The data-heavy scripts are not exercised by the tests; they need the Parquet data.

## Caveats

- 16-day window in February 2020, two days partial. Seasonality cannot be tested.
- Raw timestamps carry no timezone. The UTC to WIB conversion is an assumption that every hour-of-day and weekday number depends on.
- Watch time uses `play_duration`, which often disagrees with `end_time - play_time`.
- Web watcher IDs are probably cookie-based, and only 8% of watchers ever log in.
- Autoplay may reflect the app starting playback rather than user choice.
- Opportunity sizing assumes uniform 30% sampling and assumed realisation rates. The levers overlap and are not additive.
