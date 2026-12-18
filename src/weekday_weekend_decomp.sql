-- Clean plays, WIB days. Rules follow vidio_aprian_question_1.ipynb, plus the negative-duration drop.
-- Block 1: cleaned table. {RAW} is filled in by weekday_weekend_decomp.py.
CREATE OR REPLACE TABLE clean AS
WITH dedup AS (
    SELECT *, row_number() OVER (PARTITION BY hash_play_id ORDER BY end_time DESC, play_time DESC, play_duration DESC,
        hash(platform, playback_location, content_type, referrer_group)) rn  -- tiebreakers keep reruns identical
    FROM {RAW}
)
SELECT
    CAST(play_time + INTERVAL 7 HOUR AS DATE) AS wib_date,
    -- weekday/weekend on the WIB date (UTC+7), not the UTC play_date, isodow 6,7 = Sat,Sun
    CASE WHEN isodow(play_time + INTERVAL 7 HOUR) >= 6 THEN 'weekend' ELSE 'weekday' END AS daytype,
    playback_location, platform, content_type, referrer_group, play_duration,
    -- news-embed masking: embedded player (playback_location='embed') on a news/portal referrer
    (playback_location = 'embed' AND referrer_group IN
        ('kapanlagi','merdeka','liputan6','dream','bola','bolanet','otosia','fimela','brilio','klikdokter','billboard')
    ) AS news_embed
FROM dedup
WHERE rn = 1 AND end_time >= play_time AND play_duration >= 0 AND play_duration <= 86400
  -- full WIB days only: 2020-02-01 starts at 07:00 WIB and 2020-02-17 is cut off
  AND CAST(play_time + INTERVAL 7 HOUR AS DATE) BETWEEN DATE '2020-02-02' AND DATE '2020-02-16';

-- Block 2: one row per dimension x segment x daytype. Totals under dimension 'total'.
CREATE TABLE seg AS
WITH long AS (
    SELECT 'total' dim, 'all' seg, * FROM clean
    UNION ALL SELECT 'location', playback_location, * FROM clean
    UNION ALL SELECT 'platform', platform, * FROM clean
    UNION ALL SELECT 'content_type', content_type, * FROM clean
    UNION ALL SELECT 'referrer_group', CASE
        WHEN referrer_group IN ('kapanlagi','merdeka','liputan6','dream','bola','bolanet','otosia',
            'fimela','brilio','klikdokter','billboard') THEN 'news sites'
        WHEN referrer_group = 'internal' THEN 'internal'
        ELSE 'others' END, * FROM clean
    UNION ALL SELECT 'news_embed_x_content', CASE WHEN news_embed THEN 'news embed' ELSE 'other' END
        || ' / ' || content_type, * FROM clean
)
SELECT dim, seg, daytype,
    count(DISTINCT wib_date) AS n_days,
    count(*) / count(DISTINCT wib_date) AS plays_day,
    sum(play_duration) / 3600 / count(DISTINCT wib_date) AS hours_day,
    sum(play_duration) / 60 / count(*) AS min_per_play,
    median(play_duration) AS median_sec,
    avg((play_duration = 0)::int) AS zero_rate
FROM long
GROUP BY ALL;

-- Block 3: per-day totals (for weekend-by-weekend checks).
CREATE TABLE daily AS
SELECT wib_date, daytype, count(*) plays, sum(play_duration) / 3600 AS hrs,
    count(*) FILTER (news_embed) news_embed_plays,
    sum(play_duration) FILTER (news_embed) / 3600 news_embed_hrs,
    sum(play_duration) FILTER (content_type = 'livestreaming' AND NOT news_embed) / 3600 live_other_hrs,
    count(*) FILTER (content_type = 'livestreaming' AND NOT news_embed) live_other_plays
FROM clean GROUP BY 1, 2 ORDER BY 1;
