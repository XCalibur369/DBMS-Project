-- 1. INNER JOIN: Teams with current standings.
SELECT t.team_name, s.matches_played, s.wins, s.losses, s.points
FROM teams t
INNER JOIN standings s ON s.team_id = t.team_id;

-- 2. LEFT JOIN: Teams, including teams without standings records.
SELECT t.team_name, COALESCE(s.points, 0) AS points
FROM teams t
LEFT JOIN standings s ON s.team_id = t.team_id;

-- 3. Low-stock equivalent: teams below playoff threshold.
SELECT team_name, matches_played, points, playoff_threshold
FROM team_standings_view
WHERE points < playoff_threshold;

-- 4. Top 5 best-selling equivalent: top 5 teams by wins.
SELECT team_name, wins, points
FROM team_standings_view
ORDER BY wins DESC, points DESC
LIMIT 5;

-- 5. RIGHT JOIN: venues with matches, including venues with no match listed.
SELECT v.venue_name, v.city, m.match_id, m.match_date
FROM matches m
RIGHT JOIN venues v ON v.venue_id = m.venue_id
ORDER BY v.venue_name;

-- 6. FULL OUTER JOIN: team/standings mismatches.
SELECT t.team_id AS team_table_id, t.team_name, s.team_id AS standings_table_id, s.points
FROM teams t
FULL OUTER JOIN standings s ON s.team_id = t.team_id
WHERE t.team_id IS NULL OR s.team_id IS NULL;

-- 7. Total revenue equivalent: total runs per team from match records.
SELECT t.team_name,
       SUM(CASE WHEN m.team1_id = t.team_id THEN m.team1_runs ELSE m.team2_runs END) AS total_runs
FROM teams t
JOIN matches m ON t.team_id IN (m.team1_id, m.team2_id)
GROUP BY t.team_name
ORDER BY total_runs DESC;

-- 8. Teams that have never played in the last 30 days.
SELECT t.team_name
FROM teams t
WHERE NOT EXISTS (
    SELECT 1
    FROM matches m
    WHERE t.team_id IN (m.team1_id, m.team2_id)
      AND m.match_date >= CURRENT_DATE - INTERVAL '30 days'
);

-- 9. GROUP BY + HAVING: venues that have hosted more than one match.
SELECT v.venue_name, v.city, COUNT(m.match_id) AS matches_hosted
FROM venues v
JOIN matches m ON m.venue_id = v.venue_id
GROUP BY v.venue_name, v.city
HAVING COUNT(m.match_id) > 1
ORDER BY matches_hosted DESC;

-- 10. Nested query: team with the highest net run rate.
SELECT team_name, net_run_rate
FROM team_standings_view
WHERE net_run_rate = (
    SELECT MAX(net_run_rate)
    FROM standings
);
