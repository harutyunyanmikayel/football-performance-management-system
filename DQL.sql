-- 1. PLAYER REPORTS

-- 1.1 Player career profile summary (seasons, competitions)
-- Showing total matches, goals, assists, cards, average rating.

SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    COUNT(pms.match_id)                   AS matches_played,
    COALESCE(SUM(pms.goals), 0)           AS total_goals,
    COALESCE(SUM(pms.assists), 0)         AS total_assists,
    COALESCE(SUM(pms.yellow_cards), 0)    AS total_yellow_cards,
    COALESCE(SUM(pms.red_cards), 0)       AS total_red_cards,
    ROUND(AVG(pms.rating), 2)             AS avg_rating
FROM player p
LEFT JOIN player_match_stats pms ON p.player_id = pms.player_id
GROUP BY p.player_id, p.first_name, p.last_name
ORDER BY total_goals DESC, avg_rating DESC;


-- 1.2 Profile for a single player

SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    COUNT(pms.match_id)                    AS matches_played,
    COALESCE(SUM(pms.goals), 0)           AS total_goals,
    COALESCE(SUM(pms.assists), 0)         AS total_assists,
    COALESCE(SUM(pms.yellow_cards), 0)    AS total_yellow_cards,
    COALESCE(SUM(pms.red_cards), 0)       AS total_red_cards,
    ROUND(AVG(pms.rating), 2)             AS avg_rating
FROM player p
LEFT JOIN player_match_stats pms ON p.player_id = pms.player_id
WHERE p.player_id = 3 -- player 3 chosen
GROUP BY p.player_id, p.first_name, p.last_name;


-- 1.3 Player stats per season and competition
-- Using CTE and window function to rank top scorers.

WITH player_season_stats AS (
    SELECT
        p.player_id,
        p.first_name,
        p.last_name,
        s.name AS season_name,
        c.name AS competition_name,
        COUNT(DISTINCT mf.match_id)        AS matches_played,
        COALESCE(SUM(pms.goals), 0)        AS total_goals,
        COALESCE(SUM(pms.assists), 0)      AS total_assists,
        ROUND(AVG(pms.rating), 2)          AS avg_rating
    FROM player p
    JOIN player_match_stats pms ON p.player_id = pms.player_id
    JOIN match_fixtures mf ON pms.match_id = mf.match_id
	JOIN season s ON mf.season_id = s.season_id
	JOIN competition c ON mf.competition_id = c.competition_id
    GROUP BY p.player_id, p.first_name, p.last_name, s.name, c.name
)
SELECT
    pss.*,
    RANK() OVER (
        PARTITION BY pss.season_name, pss.competition_name
        ORDER BY pss.total_goals DESC, pss.avg_rating DESC
    ) AS goal_rank_in_league
FROM player_season_stats pss
ORDER BY pss.season_name, pss.competition_name, goal_rank_in_league;


------------------------------------------------------------
-- 2. TEAM & COMPETITION REPORTS


-- 2.1 Compute league table from match_fixtures (no stored points)
-- These are derived standings for a given season and competition.

WITH results AS (
    -- home side
    SELECT
        mf.season_id,
        mf.competition_id,
        mf.home_team_id AS team_id,
        CASE
            WHEN mf.home_score > mf.away_score THEN 3
            WHEN mf.home_score = mf.away_score THEN 1
            ELSE 0
        END AS points,
        CASE WHEN mf.home_score > mf.away_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.home_score = mf.away_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.home_score < mf.away_score THEN 1 ELSE 0 END AS losses,
        mf.home_score AS goals_for,
        mf.away_score AS goals_against
    FROM match_fixtures mf

    UNION ALL

    -- away side
    SELECT
        mf.season_id,
        mf.competition_id,
        mf.away_team_id AS team_id,
        CASE
            WHEN mf.away_score > mf.home_score THEN 3
            WHEN mf.away_score = mf.home_score THEN 1
            ELSE 0
        END AS points,
        CASE WHEN mf.away_score > mf.home_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.away_score = mf.home_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.away_score < mf.home_score THEN 1 ELSE 0 END AS losses,
        mf.away_score AS goals_for,
        mf.home_score AS goals_against
    FROM match_fixtures mf
),
aggregated AS (
    SELECT
        r.season_id,
        r.competition_id,
        r.team_id,
        SUM(r.points)         AS points,
        SUM(r.wins)           AS wins,
        SUM(r.draws)          AS draws,
        SUM(r.losses)         AS losses,
        SUM(r.goals_for)      AS goals_for,
        SUM(r.goals_against)  AS goals_against
    FROM results r
    GROUP BY r.season_id, r.competition_id, r.team_id
)
SELECT
    s.name            AS season_name,
    c.name            AS competition_name,
    t.name            AS team_name,
    a.points,
    a.wins,
    a.draws,
    a.losses,
    a.goals_for,
    a.goals_against,
    (a.goals_for - a.goals_against) AS goal_difference,
    ROW_NUMBER() OVER (
        PARTITION BY a.season_id, a.competition_id
        ORDER BY a.points DESC,
                 (a.goals_for - a.goals_against) DESC,
                 a.goals_for DESC,
                 a.wins DESC
    ) AS league_position
FROM aggregated a
JOIN team t        ON t.team_id = a.team_id
JOIN season s      ON s.season_id = a.season_id
JOIN competition c ON c.competition_id = a.competition_id
WHERE a.season_id = 1 
  AND a.competition_id = 1
ORDER BY league_position;


-- 2.2 VIEW for League table per season & competition

CREATE OR REPLACE VIEW v_league_table AS
WITH results AS (
    SELECT
        mf.season_id,
        mf.competition_id,
        mf.home_team_id AS team_id,
        CASE
            WHEN mf.home_score > mf.away_score THEN 3
            WHEN mf.home_score = mf.away_score THEN 1
            ELSE 0
        END AS points,
        CASE WHEN mf.home_score > mf.away_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.home_score = mf.away_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.home_score < mf.away_score THEN 1 ELSE 0 END AS losses,
        mf.home_score AS goals_for,
        mf.away_score AS goals_against
    FROM match_fixtures mf
    UNION ALL
    SELECT
        mf.season_id,
        mf.competition_id,
        mf.away_team_id AS team_id,
        CASE
            WHEN mf.away_score > mf.home_score THEN 3
            WHEN mf.away_score = mf.home_score THEN 1
            ELSE 0
        END AS points,
        CASE WHEN mf.away_score > mf.home_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.away_score = mf.home_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.away_score < mf.home_score THEN 1 ELSE 0 END AS losses,
        mf.away_score AS goals_for,
        mf.home_score AS goals_against
    FROM match_fixtures mf
),
aggregated AS (
    SELECT
        r.season_id,
        r.competition_id,
        r.team_id,
        SUM(r.points)         AS points,
        SUM(r.wins)           AS wins,
        SUM(r.draws)          AS draws,
        SUM(r.losses)         AS losses,
        SUM(r.goals_for)      AS goals_for,
        SUM(r.goals_against)  AS goals_against
    FROM results r
    GROUP BY r.season_id, r.competition_id, r.team_id
)
SELECT
    s.name            AS season_name,
    c.name            AS competition_name,
    t.team_id,
    t.name            AS team_name,
    a.points,
    a.wins,
    a.draws,
    a.losses,
    a.goals_for,
    a.goals_against,
    (a.goals_for - a.goals_against) AS goal_difference,
    RANK() OVER (
        PARTITION BY a.season_id, a.competition_id
        ORDER BY a.points DESC,
                 (a.goals_for - a.goals_against) DESC,
                 a.wins DESC
    ) AS league_position
FROM aggregated a
JOIN team t        ON t.team_id = a.team_id
JOIN season s      ON s.season_id = a.season_id
JOIN competition c ON c.competition_id = a.competition_id;

SELECT *
FROM v_league_table;

------------------------------------------------------------
-- 3. MATCH ANALYSIS REPORTS

-- Per-match statistics overview

SELECT
    mf.match_id,
    s.name            AS season_name,
    c.name            AS competition_name,
    th.name           AS home_team,
    ta.name           AS away_team,
    mf.match_date,
    mf.home_score,
    mf.away_score
FROM match_fixtures mf
JOIN season s      ON s.season_id = mf.season_id
JOIN competition c ON c.competition_id = mf.competition_id
JOIN team th       ON th.team_id = mf.home_team_id
JOIN team ta       ON ta.team_id = mf.away_team_id
WHERE mf.match_id = 3;


------------------------------------------------------------
-- 4. INJURY REPORTS


-- 4.1 VIEW for all injured players

CREATE OR REPLACE VIEW v_historical_injuries AS
SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    t.name AS team_name,
    i.injury_type,
    i.start_date,
    i.end_date,
    (i.end_date - i.start_date) AS days_missed
FROM injury i
JOIN player_injury pi USING (injury_id)
JOIN player p ON p.player_id = pi.player_id
LEFT JOIN team t ON t.team_id = p.team_id
WHERE i.end_date IS NOT NULL;

SELECT * FROM v_historical_injuries;

-- 4.2 Listing currently injured players

WITH avg_days AS (
    SELECT
        injury_type,
        AVG(end_date - start_date) AS avg_recovery_days
    FROM injury
    WHERE end_date IS NOT NULL
    GROUP BY injury_type
),
injuries AS (
    SELECT
        i.injury_id,
        i.injury_type,
        i.start_date,
        i.end_date,
        ad.avg_recovery_days,
        CASE
            WHEN i.end_date IS NOT NULL THEN i.end_date
            WHEN ad.avg_recovery_days IS NOT NULL
                THEN (i.start_date + (ad.avg_recovery_days || ' days')::interval)::date
            ELSE NULL
        END AS estimated_end
    FROM injury i
    LEFT JOIN avg_days ad USING (injury_type)
)
SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    t.name AS team_name,
    inj.injury_type,
    inj.start_date,
    CASE
        WHEN inj.end_date IS NOT NULL THEN inj.end_date::text
        WHEN inj.estimated_end IS NOT NULL THEN inj.estimated_end::text || ' (estimated)'
        ELSE 'till now'
    END AS end_date_display
FROM injuries inj
JOIN player_injury pi USING (injury_id)
JOIN player p ON p.player_id = pi.player_id
LEFT JOIN team t ON t.team_id = p.team_id
WHERE inj.end_date IS NULL
   OR inj.end_date >= CURRENT_DATE;


-- 4.3 Injury burden per team

CREATE OR REPLACE FUNCTION team_injury_stats(
    start_date DATE,
    end_date   DATE
)
RETURNS TABLE (
    team_id INT,
    team_name TEXT,
    total_injury_days INT,
    total_injuries INT
)
LANGUAGE sql
AS $$
WITH injury_overlap AS (
    -- Determine overlap between injury period and the requested window
    SELECT
        pi.player_id,
        p.team_id,
        i.injury_id,
        GREATEST(i.start_date, start_date) AS from_date,
        LEAST(
            COALESCE(i.end_date, CURRENT_DATE),
            end_date
        ) AS to_date
    FROM injury i
    JOIN player_injury pi ON pi.injury_id = i.injury_id
    JOIN player p         ON p.player_id = pi.player_id
    WHERE i.start_date <= end_date
      AND COALESCE(i.end_date, CURRENT_DATE) >= start_date
),
injury_days_calc AS (
    -- Compute number of injury days 
    SELECT
        team_id,
        injury_id,
        CASE
            WHEN to_date >= from_date
                THEN (to_date - from_date + 1)
            ELSE 0
        END AS injury_days
    FROM injury_overlap
)
SELECT
    t.team_id,
    t.name AS team_name,
    SUM(idc.injury_days) AS total_injury_days,
    COUNT(DISTINCT idc.injury_id) AS total_injuries
FROM injury_days_calc idc
JOIN team t ON t.team_id = idc.team_id
GROUP BY t.team_id, t.name
ORDER BY total_injury_days DESC, total_injuries DESC;
$$;

SELECT * FROM team_injury_stats('2023-01-01', '2023-12-31');


------------------------------------------------------------
-- 5. TRANSFER MARKET REPORTS


-- 5.1 Transfer history for a given player

SELECT
    tr.transfer_id,
    p.first_name || ' ' || p.last_name AS player_name,
    tr.contract_length_months,
    tr.fee,
    tfrom.name   AS from_team_name,
    tto.name     AS to_team_name,
	tr.transfer_date
FROM transfer tr
JOIN player_transfer pt       ON pt.transfer_id = tr.transfer_id
LEFT JOIN transfer_from_team tf ON tf.transfer_id = tr.transfer_id
LEFT JOIN transfer_to_team   tt ON tt.transfer_id = tr.transfer_id
LEFT JOIN team tfrom         ON tfrom.team_id = tf.team_id
LEFT JOIN team tto           ON tto.team_id = tt.team_id
LEFT JOIN player p ON p.player_id = pt.player_id
WHERE pt.player_id = 12
ORDER BY tr.transfer_date;


-- 5.2 Transfer spending & income per team

WITH fees_out AS (
    SELECT
        tf.team_id,
        SUM(tr.fee) AS total_spent
    FROM transfer tr
    JOIN transfer_from_team tf ON tf.transfer_id = tr.transfer_id
    GROUP BY tf.team_id
),
fees_in AS (
    SELECT
        tt.team_id,
        SUM(tr.fee) AS total_received
    FROM transfer tr
    JOIN transfer_to_team tt ON tt.transfer_id = tr.transfer_id
    GROUP BY tt.team_id
)
SELECT
    t.team_id,
    t.name                      AS team_name,
    COALESCE(fo.total_spent, 0)    AS total_spent,
    COALESCE(fi.total_received, 0) AS total_received,
    COALESCE(fi.total_received, 0) - COALESCE(fo.total_spent, 0) AS net_balance
FROM team t
LEFT JOIN fees_out fo ON fo.team_id = t.team_id
LEFT JOIN fees_in fi  ON fi.team_id = t.team_id
ORDER BY net_balance DESC;  


------------------------------------------------------------
-- 6. USER REPORTS


-- 6.1 User counts by status

SELECT
    status,
    COUNT(*) AS user_count
FROM user_account
GROUP BY status;


-- 6.2 List admins, managers, fans

-- Admins
SELECT
    ua.user_id,
    ua.username,
    ua.email,
    au.role_title,
    au.permissions
FROM user_account ua
JOIN admin_user au ON au.user_id = ua.user_id;

-- Managers
SELECT
    ua.user_id,
    ua.username,
    ua.email,
    t.name AS team_name,
    tm.contract_start_date,
    tm.contract_end_date
FROM user_account ua
JOIN team_manager tm ON tm.user_id = ua.user_id
LEFT JOIN team t ON t.team_id = tm.team_id;

-- Fans
SELECT
    ua.user_id,
    ua.username,
    ua.email,
    f.favorite_team,
    f.favorite_country,
    f.membership
FROM user_account ua
JOIN fan f ON f.user_id = ua.user_id;


-- 6.3 Fan engagement – most followed teams & players

-- Top followed teams
SELECT
    t.team_id,
    t.name AS team_name,
    COUNT(*) AS followers
FROM fan f
JOIN team t ON t.team_id = f.favorite_team
GROUP BY t.team_id, t.name
ORDER BY followers DESC, team_name;

-- Top followed national teams

SELECT
    t.team_id,
    t.name AS country_name,
    COUNT(*) AS followers
FROM fan f
JOIN team t ON t.team_id = f.favorite_country
GROUP BY t.team_id, t.name
ORDER BY followers DESC, country_name;

-- Top followed players
SELECT
    p.player_id,
    p.first_name,
    p.last_name,
    COUNT(*) AS followers
FROM fan_favorite_player ffp
JOIN player p ON p.player_id = ffp.player_id
GROUP BY p.player_id, p.first_name, p.last_name
ORDER BY followers DESC, p.last_name, p.first_name;

------------------------------------------------------------
-- 7. CATEGORICAL DATA
-- 7.1 Player performance

SELECT
    p.player_id,
    p.first_name || ' ' || p.last_name AS player_name,
    t.name AS team_name,
    COUNT(pms.match_id) AS matches,
    ROUND(AVG(pms.rating), 2) AS avg_rating,
    CASE
        WHEN AVG(pms.rating) >= 7.2 THEN 'Excellent form'
        WHEN AVG(pms.rating) >= 6.7 THEN 'Solid and consistent'
        WHEN AVG(pms.rating) >= 6.0 THEN 'Average performer'
        ELSE 'Underperforming'
    END AS performance_category
FROM player p
LEFT JOIN team t ON t.team_id = p.team_id
LEFT JOIN player_match_stats pms ON p.player_id = pms.player_id
GROUP BY p.player_id, t.name;

-- 7.2 Team spending categories

SELECT
    t.team_id,
    t.name AS team_name,
    COALESCE(fi.total_received, 0) AS income,
    COALESCE(fo.total_spent, 0)    AS spending,
    (COALESCE(fi.total_received, 0) - COALESCE(fo.total_spent, 0)) AS net_balance,
    CASE
        WHEN COALESCE(fo.total_spent, 0) > 450000000 THEN 'Heavy spender'
        WHEN COALESCE(fo.total_spent, 0) > 280000000 THEN 'Moderate spender'
        ELSE 'Low spender'
    END AS spending_profile
FROM team t
JOIN competition c ON c.competition_id = t.competition_id
LEFT JOIN (
    SELECT team_id, SUM(tr.fee) AS total_spent
    FROM transfer_from_team tf
    JOIN transfer tr ON tr.transfer_id = tf.transfer_id
    GROUP BY team_id
) fo ON fo.team_id = t.team_id
LEFT JOIN (
    SELECT team_id, SUM(tr.fee) AS total_received
    FROM transfer_to_team tt
    JOIN transfer tr ON tr.transfer_id = tt.transfer_id
    GROUP BY team_id
) fi ON fi.team_id = t.team_id
WHERE c.type <> 'International'
ORDER BY net_balance DESC;


-- 7.3 Fanbase categories
SELECT
    t.team_id,
    t.name AS team_name,
    COUNT(f.user_id) AS fan_count,
    CASE
        WHEN COUNT(f.user_id) > 20 THEN 'Large fanbase'
        WHEN COUNT(f.user_id) > 5 THEN 'Medium fanbase'
        ELSE 'Small fanbase'
    END AS fanbase_category
FROM team t
LEFT JOIN fan f ON f.favorite_team = t.team_id
GROUP BY t.team_id, t.name
ORDER BY fan_count DESC;