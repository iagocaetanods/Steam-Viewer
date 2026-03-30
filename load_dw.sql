INSERT INTO dw.dim_game (appid, name)
SELECT DISTINCT appid, name
FROM staging.games
ON CONFLICT DO NOTHING;


INSERT INTO dw.dim_time (date, hour)
SELECT DISTINCT
    DATE(collected_at),
    EXTRACT(HOUR FROM collected_at)
FROM staging.games;


INSERT INTO dw.fact_players (game_id, time_id, player_count)
SELECT
    g.id,
    t.id,
    s.player_count
FROM staging.games s
JOIN dw.dim_game g ON s.appid = g.appid
JOIN dw.dim_time t 
    ON DATE(s.collected_at) = t.date
   AND EXTRACT(HOUR FROM s.collected_at) = t.hour;
