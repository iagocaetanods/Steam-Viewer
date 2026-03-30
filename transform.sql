INSERT INTO staging.games (appid, name, player_count, rank, collected_at)
SELECT
    (game->>'appid')::INT,
    game->>'name',
    (game->>'player_count')::INT,
    (game->>'rank')::INT,
    CURRENT_TIMESTAMP
FROM raw.steam_games,
LATERAL jsonb_array_elements(payload->'response'->'ranks') AS game;
