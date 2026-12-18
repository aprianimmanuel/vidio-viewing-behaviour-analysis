# Weekday vs weekend plays, 2-16 Feb 2020 (WIB)

**Headline: Weekend plays fall 5.4% because news-site embeds drop; watch hours stay flat.**

## Takeaways

1. Embedded plays from news sites fall 150k per day on weekends (794k to 644k, -19%). Everything else grows 63k per day (+7.9%), led by direct livestream plays (+59k per day). Watch hours barely move (-0.18%): embeds add almost no hours (0.6 min per play), so losing them costs about 1.9k hours per day, which direct/app viewing replaces.
2. The "hidden weekend growth in long-form viewing" claim is only partly supported. Non-news livestream plays rise 11% but hours do not (114.2k to 113.6k per day) because minutes per play drop from 12.7 to 11.3, so the extra plays are shorter. Hours shift from web-desktop (-3.0k per day) to app-android (+2.2k) and "others" referrers (+2.1k).

## Method

Cleaning follows `vidio_aprian_question_1.ipynb`: latest `end_time` per `hash_play_id`, drop `end_time < play_time`, drop negative duration and over 24 h, keep zero-duration plays. Times shifted UTC to WIB (+7). Weekday is Mon-Fri on the WIB date. Only full WIB days are used (2-16 Feb: 10 weekdays, 5 weekend days; 1 Feb starts at 07:00 WIB and 17 Feb is cut off), so all figures are daily averages. News-embed masking means `playback_location = 'embed'` with a news/portal `referrer_group` (kapanlagi, merdeka, liputan6, dream, bola, bolanet, otosia, fimela, brilio, klikdokter, billboard). Platform includes tv-webos (35k plays), not in the requested list. Code: `src/weekday_weekend_decomp.py` and `.sql`. Full table: `weekday_weekend_contribution.md` / `.csv`; chart: `figures/weekday_weekend_waterfall.png`; permutation output: `weekday_weekend_permutation.csv`. Dedup ties on equal `end_time` are broken by play_time, play_duration, then a row hash, so reruns are identical.

## Reconciliation (flag if over 0.5%)

| metric | computed | quoted | gap |
|---|---|---|---|
| weekday plays/day | 1,598,511 | 1.60M | -0.09% |
| weekend plays/day | 1,511,973 | 1.51M | +0.13% |
| weekday hours/day | 184,111 | 184k | +0.06% |
| weekend hours/day | 183,780 | 184k | -0.12% |

No gap over 0.5%. Total cleaned plays in the 15 full days: 23.54M. The quoted 23.56M was not reproduced exactly: it likely spans the 16 UTC days rather than 15 full WIB days, which I did not verify.

## Contribution to the weekend-minus-weekday delta (-86.5k plays/day, -0.3k hours/day)

Shares sum to 100% per dimension; above 100% means offset by segments that grew. Shares of the hours delta are large because that delta is near zero, so read the absolute change instead.

| dimension | segment | plays delta/day | share | hours delta/day |
|---|---|---|---|---|
| location | embed | -156.7k | 181% | -1.9k |
| location | direct | +70.1k | -81% | +1.6k |
| content type | vod | -139.1k | 161% | +0.3k |
| content type | livestreaming | +51.8k | -60% | -0.9k |
| content type | catchup | +0.7k | -1% | +0.3k |
| referrer | news sites | -149.7k | 173% | -1.8k |
| referrer | internal | +12.6k | -15% | -0.6k |
| referrer | others | +50.6k | -58% | +2.1k |
| platform | web-mobile | -80.4k | 93% | -0.7k |
| platform | web-desktop | -57.3k | 66% | -3.0k |
| platform | app-android | +29.2k | -34% | +2.2k |
| platform | tv-android | +16.3k | -19% | +0.8k |

Remaining platforms and the volume-vs-minutes-per-play split of the hours delta are in the CSV. Median duration and zero-duration rate by segment are in the full table; the zero-duration rate is about 1 point higher for direct and livestream plays on weekends.

## Hypothesis check: fewer workday news-site embeds mask real weekend long-form / Live TV growth

Verdict: partly supported for plays, not supported for watch time, and not shown to be causal.

- News-embed plays: 794k weekday vs 644k weekend per day (exact permutation test over day labels, all 3,003 splits, two-sided; p = 0.048). Non-news-embed plays: 804k vs 868k (p = 0.12). The total play gap (-86.5k) is inside normal day-to-day variation (weekday daily SD is 151k; p = 0.27; watch hours, p = 0.97), so even the 5.4% is weak evidence of a stable weekly pattern.
- Live TV outside news embeds: plays +59k per day (+11%), hours -0.5k per day, minutes per play 12.7 to 11.3. This is more short sessions, not longer viewing.
- Long-form growth: catchup (+0.3k hours) and non-news VOD (+1.7k hours) grow slightly but are small next to the 114k live hours.

Alternative explanations not ruled out:

- Weeks differ. News-embed plays on weekdays were 733k in week 1 and 856k in week 2; 12-13 Feb weekdays peaked at 1.8M plays and 14 Feb (Fri) fell to 1.38M, while 15 Feb (Sat) had 844k news-embed plays, far above the other weekend days (555-674k). I did not check any calendar or event source, so I cannot say what drove these days.
- Only 5 weekend days and 2 weekends; a different two weeks could flip the sign.
- Sample: a 30% sample adds little noise to daily counts at this volume if plays are sampled independently. If sampling is by user or content, day-level bias is possible; the sampling unit is not documented here.
- Referrer grouping is my choice; other news referrers may be in "others" (7.9M plays) and "empty".
- Mix shifts inside platforms (web-desktop minutes per play rise 3.2 on weekends while its plays drop) may reflect viewer type, not content.
