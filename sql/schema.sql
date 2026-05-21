DROP VIEW IF EXISTS team_standings_view;

DROP TABLE IF EXISTS matches CASCADE;
DROP TABLE IF EXISTS standings CASCADE;
DROP TABLE IF EXISTS teams CASCADE;
DROP TABLE IF EXISTS owners CASCADE;
DROP TABLE IF EXISTS venues CASCADE;
DROP TABLE IF EXISTS alerts CASCADE;
DROP TABLE IF EXISTS seasons CASCADE;

CREATE TABLE seasons (
    season_year INT PRIMARY KEY,
    title VARCHAR(80) NOT NULL UNIQUE,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    CHECK (end_date >= start_date)
);

CREATE TABLE owners (
    owner_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_name VARCHAR(100) NOT NULL UNIQUE,
    contact VARCHAR(20),
    email VARCHAR(120) UNIQUE,
    CHECK (email IS NULL OR email LIKE '%@%')
);

CREATE TABLE venues (
    venue_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    venue_name VARCHAR(120) NOT NULL UNIQUE,
    city VARCHAR(80) NOT NULL,
    capacity INT DEFAULT 0 CHECK (capacity >= 0),
    contact_email VARCHAR(120) UNIQUE,
    CHECK (contact_email IS NULL OR contact_email LIKE '%@%')
);

CREATE TABLE teams (
    team_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL UNIQUE,
    short_name VARCHAR(5) NOT NULL UNIQUE,
    home_city VARCHAR(80) NOT NULL,
    captain VARCHAR(100) NOT NULL,
    coach VARCHAR(100),
    owner_id INT REFERENCES owners(owner_id) ON DELETE SET NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (char_length(short_name) BETWEEN 2 AND 5)
);

CREATE TABLE standings (
    team_id INT PRIMARY KEY REFERENCES teams(team_id) ON DELETE CASCADE,
    matches_played INT NOT NULL DEFAULT 0 CHECK (matches_played >= 0),
    wins INT NOT NULL DEFAULT 0 CHECK (wins >= 0),
    losses INT NOT NULL DEFAULT 0 CHECK (losses >= 0),
    no_result INT NOT NULL DEFAULT 0 CHECK (no_result >= 0),
    points INT NOT NULL DEFAULT 0 CHECK (points >= 0),
    runs_for INT NOT NULL DEFAULT 0 CHECK (runs_for >= 0),
    runs_against INT NOT NULL DEFAULT 0 CHECK (runs_against >= 0),
    net_run_rate NUMERIC(6,3) NOT NULL DEFAULT 0,
    playoff_threshold INT NOT NULL DEFAULT 14 CHECK (playoff_threshold >= 0),
    CHECK (matches_played = wins + losses + no_result)
);

CREATE TABLE matches (
    match_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    season_year INT NOT NULL REFERENCES seasons(season_year),
    match_date DATE NOT NULL,
    venue_id INT REFERENCES venues(venue_id) ON DELETE SET NULL,
    team1_id INT NOT NULL REFERENCES teams(team_id),
    team2_id INT NOT NULL REFERENCES teams(team_id),
    team1_runs INT NOT NULL DEFAULT 0 CHECK (team1_runs >= 0),
    team1_wickets INT NOT NULL DEFAULT 0 CHECK (team1_wickets BETWEEN 0 AND 10),
    team2_runs INT NOT NULL DEFAULT 0 CHECK (team2_runs >= 0),
    team2_wickets INT NOT NULL DEFAULT 0 CHECK (team2_wickets BETWEEN 0 AND 10),
    winner_team_id INT REFERENCES teams(team_id),
    cricinfo_match_id BIGINT UNIQUE,
    status VARCHAR(20) NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled', 'live', 'completed', 'abandoned')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (team1_id <> team2_id),
    CHECK (winner_team_id IS NULL OR winner_team_id IN (team1_id, team2_id))
);

CREATE TABLE alerts (
    alert_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id INT REFERENCES teams(team_id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'warning'
        CHECK (severity IN ('info', 'warning', 'critical')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE VIEW team_standings_view AS
SELECT
    t.team_id,
    t.team_name,
    t.short_name,
    t.home_city,
    t.captain,
    s.matches_played,
    s.wins,
    s.losses,
    s.no_result,
    s.points,
    s.net_run_rate,
    s.playoff_threshold
FROM teams t
LEFT JOIN standings s ON s.team_id = t.team_id;

CREATE OR REPLACE FUNCTION calculate_simplified_nrr(team_runs_for INT, team_runs_against INT, total_matches INT)
RETURNS NUMERIC(6,3)
LANGUAGE plpgsql
AS $$
BEGIN
    IF total_matches = 0 THEN
        RETURN 0;
    END IF;

    RETURN ROUND(((team_runs_for - team_runs_against)::NUMERIC / total_matches), 3);
END;
$$;

CREATE OR REPLACE PROCEDURE create_standing_for_team(p_team_id INT)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO standings (team_id)
    VALUES (p_team_id)
    ON CONFLICT (team_id) DO NOTHING;
END;
$$;

CREATE OR REPLACE FUNCTION create_zero_standing()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    CALL create_standing_for_team(NEW.team_id);
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_create_zero_standing
AFTER INSERT ON teams
FOR EACH ROW
EXECUTE FUNCTION create_zero_standing();

CREATE OR REPLACE FUNCTION update_standings_after_match()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    team1_points INT := 0;
    team2_points INT := 0;
    team1_wins INT := 0;
    team2_wins INT := 0;
    team1_losses INT := 0;
    team2_losses INT := 0;
    no_result_value INT := 0;
BEGIN
    IF NEW.status <> 'completed' AND NEW.status <> 'abandoned' THEN
        RETURN NEW;
    END IF;

    IF NEW.status = 'abandoned' OR NEW.winner_team_id IS NULL THEN
        team1_points := 1;
        team2_points := 1;
        no_result_value := 1;
    ELSIF NEW.winner_team_id = NEW.team1_id THEN
        team1_points := 2;
        team1_wins := 1;
        team2_losses := 1;
    ELSE
        team2_points := 2;
        team2_wins := 1;
        team1_losses := 1;
    END IF;

    UPDATE standings
    SET matches_played = matches_played + 1,
        wins = wins + team1_wins,
        losses = losses + team1_losses,
        no_result = no_result + no_result_value,
        points = points + team1_points,
        runs_for = runs_for + NEW.team1_runs,
        runs_against = runs_against + NEW.team2_runs,
        net_run_rate = calculate_simplified_nrr(runs_for + NEW.team1_runs, runs_against + NEW.team2_runs, matches_played + 1)
    WHERE team_id = NEW.team1_id;

    UPDATE standings
    SET matches_played = matches_played + 1,
        wins = wins + team2_wins,
        losses = losses + team2_losses,
        no_result = no_result + no_result_value,
        points = points + team2_points,
        runs_for = runs_for + NEW.team2_runs,
        runs_against = runs_against + NEW.team1_runs,
        net_run_rate = calculate_simplified_nrr(runs_for + NEW.team2_runs, runs_against + NEW.team1_runs, matches_played + 1)
    WHERE team_id = NEW.team2_id;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_update_standings_after_match
AFTER INSERT ON matches
FOR EACH ROW
EXECUTE FUNCTION update_standings_after_match();

CREATE OR REPLACE FUNCTION warn_low_points()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    team_label VARCHAR(100);
BEGIN
    IF NEW.matches_played >= 8 AND NEW.points < NEW.playoff_threshold THEN
        SELECT team_name INTO team_label FROM teams WHERE team_id = NEW.team_id;

        INSERT INTO alerts (team_id, message, severity)
        VALUES (
            NEW.team_id,
            team_label || ' is below the playoff threshold after ' || NEW.matches_played || ' matches.',
            'warning'
        );

        RAISE NOTICE '% is below the playoff threshold.', team_label;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_warn_low_points
AFTER UPDATE ON standings
FOR EACH ROW
EXECUTE FUNCTION warn_low_points();

CREATE OR REPLACE PROCEDURE add_team_with_optional_owner(
    p_team_name VARCHAR,
    p_short_name VARCHAR,
    p_home_city VARCHAR,
    p_captain VARCHAR,
    p_coach VARCHAR,
    p_owner_id INT DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO teams (team_name, short_name, home_city, captain, coach, owner_id)
    VALUES (p_team_name, p_short_name, p_home_city, p_captain, p_coach, p_owner_id);
END;
$$;

-- Schema alteration examples required by the project statement.
ALTER TABLE teams ADD COLUMN founded_year INT CHECK (founded_year IS NULL OR founded_year BETWEEN 2008 AND 2026);
ALTER TABLE teams DROP COLUMN founded_year;
ALTER TABLE venues ALTER COLUMN capacity TYPE BIGINT;
