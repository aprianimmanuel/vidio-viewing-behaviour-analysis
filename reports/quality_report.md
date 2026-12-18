# Data quality report

## Row count

|     rows |
|---------:|
| 23739266 |

## Null rate per column (%)

| column_name       |   null_pct |
|:------------------|-----------:|
| city              |    100     |
| utm_campaign      |     99.957 |
| utm_source        |     99.9   |
| utm_medium        |     99.9   |
| genre_name        |     95.112 |
| hash_film_id      |     94.561 |
| season_name       |     94.552 |
| film_title        |     94.55  |
| app_version       |     67.429 |
| stream_type       |     63.471 |
| autoplay          |     36.548 |
| category_name     |     36.529 |
| completed         |     36.529 |
| browser_version   |     33.885 |
| flash_version     |     32.73  |
| os_name           |     31.693 |
| browser_name      |     31.628 |
| referrer          |      5.441 |
| average_bitrate   |      4.729 |
| player_name       |      3.061 |
| os_version        |      0.362 |
| total_bytes       |      0     |
| has_ad            |      0     |
| playback_location |      0     |
| hash_watcher_id   |      0     |
| hash_visit_id     |      0     |
| referrer_group    |      0     |
| buffer_duration   |      0     |
| app_name          |      0     |
| hash_event_id     |      0     |
| is_premium        |      0     |
| bitrate_range     |      0     |
| hash_content_id   |      0     |
| play_duration     |      0     |
| content_type      |      0     |
| end_time          |      0     |
| title             |      0     |
| play_time         |      0     |
| platform          |      0     |
| is_login          |      0     |
| hash_play_id      |      0     |

## Duplicate hash_play_id

|   dup_ids |   rows_in_dup_ids |   extra_rows |
|----------:|------------------:|-------------:|
|     53337 |            108547 |        55210 |

## end_time < play_time

|   rows |   pct |
|-------:|------:|
| 124399 | 0.524 |

## play_duration vs (end_time - play_time) seconds

|   rows_compared |   pct_within_2s |   pct_duration_longer |   pct_duration_shorter |   median_diff |   p01_diff |   p99_diff |
|----------------:|----------------:|----------------------:|-----------------------:|--------------:|-----------:|-----------:|
|     2.37393e+07 |           42.75 |                 25.06 |                  32.18 |             0 |      -7452 |       2956 |

## Date range

| min_play            | max_play            | min_end             | max_end             |   days |
|:--------------------|:--------------------|:--------------------|:--------------------|-------:|
| 2020-02-01 09:00:09 | 2020-02-16 16:59:59 | 2020-02-01 09:05:27 | 2020-02-16 16:59:59 |     16 |

## Rows per play_date

| play_date           |    rows |
|:--------------------|--------:|
| 2020-02-01 00:00:00 |  216813 |
| 2020-02-02 00:00:00 | 1460069 |
| 2020-02-03 00:00:00 | 1518629 |
| 2020-02-04 00:00:00 | 1550793 |
| 2020-02-05 00:00:00 | 1464542 |
| 2020-02-06 00:00:00 | 1558373 |
| 2020-02-07 00:00:00 | 1545642 |
| 2020-02-08 00:00:00 | 1417222 |
| 2020-02-09 00:00:00 | 1479527 |
| 2020-02-10 00:00:00 | 1738624 |
| 2020-02-11 00:00:00 | 1719955 |
| 2020-02-12 00:00:00 | 1827540 |
| 2020-02-13 00:00:00 | 1812986 |
| 2020-02-14 00:00:00 | 1343016 |
| 2020-02-15 00:00:00 | 1726126 |
| 2020-02-16 00:00:00 | 1359409 |

## play_duration outliers (seconds)

|   min |   p50 |   p99 |   p999 |    max |   negative |        zero |   over_24h |   over_6h |   beyond_q3_plus_3iqr |
|------:|------:|------:|-------:|-------:|-----------:|------------:|-----------:|----------:|----------------------:|
|     0 |    40 |  6253 |  19380 | 180840 |          0 | 5.66497e+06 |         47 |     18537 |           3.45488e+06 |

## Distinct values: platform

| value       |     rows |    pct |
|:------------|---------:|-------:|
| web-mobile  | 13681290 | 57.631 |
| app-android |  5789740 | 24.389 |
| web-desktop |  2288028 |  9.638 |
| tv-android  |  1319735 |  5.559 |
| app-ios     |   398747 |  1.68  |
| tv-tizen    |   226553 |  0.954 |
| tv-webos    |    35173 |  0.148 |

## Distinct values: content_type

| value         |     rows |    pct |
|:--------------|---------:|-------:|
| vod           | 14977046 | 63.09  |
| livestreaming |  8671739 | 36.529 |
| catchup       |    90481 |  0.381 |

## Distinct values: playback_location

| value   |     rows |    pct |
|:--------|---------:|-------:|
| embed   | 12035514 | 50.699 |
| direct  | 11703752 | 49.301 |
