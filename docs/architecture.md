# IPL Tracker — Architecture & Flow

## Table of Contents
1. [Big Picture](#1-big-picture)
2. [Database Tables](#2-database-tables)
3. [How Tables Are Related](#3-how-tables-are-related)
4. [What the Database Does Automatically](#4-what-the-database-does-automatically)
5. [Views](#5-views)
6. [Functions & Stored Procedures](#6-functions--stored-procedures)
7. [Flask App — Page by Page](#7-flask-app--page-by-page)
8. [ESPN Cricinfo Daily Sync](#8-espn-cricinfo-daily-sync)
9. [End-to-End: What Happens When a Match Is Saved](#9-end-to-end-what-happens-when-a-match-is-saved)

---

## 1. Big Picture

```
Browser  ──►  Flask (app.py)  ──►  PostgreSQL
                  │
                  └──►  ESPN Cricinfo API  (once a day, 6 AM IST)
```

- **Flask** is the web server. It receives clicks and form submissions from the browser, talks to the database, and sends back HTML pages.
- **PostgreSQL** is the database. It stores all data and also enforces rules, does calculations, and fires automatic actions through triggers.
- **ESPN Cricinfo** is the external data source. The app fetches completed IPL match results from it once a day and saves them to the database.

---

## 2. Database Tables

There are 7 tables.

### `seasons`
Stores one row per IPL season year.

| Column | Type | Notes |
|---|---|---|
| `season_year` | INT | Primary key (e.g. 2026) |
| `title` | VARCHAR | e.g. "IPL 2026", must be unique |
| `start_date` | DATE | |
| `end_date` | DATE | Must be ≥ start_date (CHECK constraint) |

---

### `owners`
The company or group that owns a franchise.

| Column | Type | Notes |
|---|---|---|
| `owner_id` | INT | Auto-generated primary key |
| `owner_name` | VARCHAR | Unique |
| `contact` | VARCHAR | Phone number |
| `email` | VARCHAR | Unique; must contain `@` (CHECK constraint) |

---

### `venues`
Cricket stadiums where matches are played.

| Column | Type | Notes |
|---|---|---|
| `venue_id` | INT | Auto-generated primary key |
| `venue_name` | VARCHAR | Unique |
| `city` | VARCHAR | Used to match against Cricinfo data |
| `capacity` | INT | Must be ≥ 0 |
| `contact_email` | VARCHAR | Must contain `@` |

---

### `teams`
The IPL franchises.

| Column | Type | Notes |
|---|---|---|
| `team_id` | INT | Auto-generated primary key |
| `team_name` | VARCHAR | e.g. "Mumbai Indians", unique |
| `short_name` | VARCHAR(5) | e.g. "MI", 2–5 characters, unique |
| `home_city` | VARCHAR | |
| `captain` | VARCHAR | |
| `coach` | VARCHAR | |
| `owner_id` | INT | Foreign key → `owners`. If owner deleted, set to NULL |

**On insert:** A trigger automatically creates a zero-filled row in `standings` for this team (see Section 4).

---

### `standings`
One row per team; tracks their points table position.

| Column | Type | Notes |
|---|---|---|
| `team_id` | INT | Primary key + foreign key → `teams` |
| `matches_played` | INT | Must equal wins + losses + no_result (CHECK constraint) |
| `wins` | INT | |
| `losses` | INT | |
| `no_result` | INT | Abandoned matches |
| `points` | INT | Win = 2 pts, No-result = 1 pt, Loss = 0 pts |
| `runs_for` | INT | Total runs scored across all matches |
| `runs_against` | INT | Total runs conceded |
| `net_run_rate` | NUMERIC | Recalculated automatically on each match insert |
| `playoff_threshold` | INT | Default 14; teams below this after 8+ matches trigger an alert |

**Updated automatically** every time a completed match is inserted (see Section 4).

---

### `matches`
One row per match played.

| Column | Type | Notes |
|---|---|---|
| `match_id` | INT | Auto-generated primary key |
| `season_year` | INT | Foreign key → `seasons` |
| `match_date` | DATE | |
| `venue_id` | INT | Foreign key → `venues`. If venue deleted, set to NULL |
| `team1_id` | INT | Foreign key → `teams`. Must differ from team2 |
| `team2_id` | INT | Foreign key → `teams` |
| `team1_runs` | INT | Runs scored by team 1 |
| `team1_wickets` | INT | 0–10 |
| `team2_runs` | INT | |
| `team2_wickets` | INT | 0–10 |
| `winner_team_id` | INT | Must be team1 or team2 (or NULL if abandoned) |
| `cricinfo_match_id` | BIGINT | ESPN Cricinfo's own ID; unique; prevents duplicate imports |
| `status` | VARCHAR | One of: `scheduled`, `live`, `completed`, `abandoned` |

**On insert:** A trigger fires and updates both teams' standings rows (see Section 4).

---

### `alerts`
Warning log for teams that drop below the playoff threshold.

| Column | Type | Notes |
|---|---|---|
| `alert_id` | INT | Auto-generated primary key |
| `team_id` | INT | Foreign key → `teams`. Cascade delete |
| `message` | TEXT | Human-readable description |
| `severity` | VARCHAR | One of: `info`, `warning`, `critical` |
| `created_at` | TIMESTAMP | Default: current time |

Written automatically by a trigger when a team falls below the playoff threshold (see Section 4).

---

## 3. How Tables Are Related

```
seasons ──────────────────────┐
                              ▼
owners ──► teams ──────────► matches ◄── venues
              │
              ▼
          standings
              │
              ▼
           alerts
```

Key cascade behaviours:
- Delete a **team** → its standings row and alerts are also deleted.
- Delete a **match** → nothing else is deleted (no dependents).
- Delete an **owner** → the team's `owner_id` becomes NULL (team survives).
- Delete a **venue** → the match's `venue_id` becomes NULL (match survives).

---

## 4. What the Database Does Automatically

These are **triggers** — code that runs inside PostgreSQL without Flask doing anything.

### Trigger 1 — `trg_create_zero_standing`
**When:** After a new team is inserted into `teams`.  
**What it does:** Calls the procedure `create_standing_for_team()` which inserts a row of all-zeros into `standings` for that team.  
**Why:** Every team must have a standings row from day one so reports and views always return data for every team.

---

### Trigger 2 — `trg_update_standings_after_match`
**When:** After a new row is inserted into `matches`.  
**What it does:** Calls `update_standings_after_match()` which:
1. Checks the match status. Only acts on `completed` or `abandoned`.
2. Decides points:
   - Winner gets **2 points**, loser gets **0**.
   - Abandoned or no winner → both teams get **1 point** each (no_result).
3. Updates both teams' `standings` rows: increments matches_played, wins/losses/no_result, points, runs_for, runs_against.
4. Recalculates `net_run_rate` using the `calculate_simplified_nrr()` function.

**Why:** Standings are always up to date the moment a match is recorded, with no extra work from Flask.

---

### Trigger 3 — `trg_warn_low_points`
**When:** After any `standings` row is updated.  
**What it does:** Calls `warn_low_points()` which checks: if a team has played ≥ 8 matches and their points are below `playoff_threshold` (default 14), it inserts a `warning` row into `alerts`.  
**Why:** Automates the alerts page — no manual monitoring needed.

---

## 5. Views

Views are saved SQL queries. Flask queries them like normal tables.

### `team_standings_view`
Joins `teams` + `standings`. Returns every team with their full points table data.  
Used on: Dashboard, Teams list, Team detail, Alerts page, Reports.

```
teams  LEFT JOIN  standings  →  team_standings_view
```

The LEFT JOIN means teams with no standings row still appear (with NULLs for stats).

---

## 6. Functions & Stored Procedures

### Function: `calculate_simplified_nrr(runs_for, runs_against, total_matches)`
Takes three integers and returns a decimal Net Run Rate.  
Formula: `(runs_for − runs_against) / total_matches`  
Returns 0 if `total_matches = 0` to avoid division by zero.  
Called inside Trigger 2 every time standings are updated.

---

### Procedure: `create_standing_for_team(p_team_id)`
Inserts a zero-filled standings row for a given team.  
Uses `ON CONFLICT DO NOTHING` so it is safe to call multiple times.  
Called by Trigger 1 whenever a new team is inserted.

---

### Procedure: `add_team_with_optional_owner(name, short_name, city, captain, coach, owner_id)`
Inserts a team, with `owner_id` being optional (defaults to NULL).  
Used in `seed.sql` to insert the six IPL teams cleanly.

---

## 7. Flask App — Page by Page

Each page is a function in [app.py](../app.py). Flask reads from the DB via `fetch_all` / `fetch_one` and passes the data to an HTML template.

| URL | Template | What it queries |
|---|---|---|
| `/` | `index.html` | `team_standings_view` (sorted by points), last 8 matches |
| `/teams` | `teams.html` | teams + owners + standings |
| `/teams/<id>` | `team_detail.html` | `team_standings_view`, match history for that team |
| `/matches/new` | `match_form.html` | Form to INSERT a match; triggers fire automatically after save |
| `/alerts` | `alerts.html` | `team_standings_view` (below threshold), `alerts` table |
| `/reports` | `reports.html` | Top 5 teams by points from `team_standings_view` |
| `/csv` | `csv_tools.html` | Upload a CSV → INSERT teams; download standings as CSV |
| `/export/standings.csv` | — | Returns a downloadable CSV of `team_standings_view` |

### Helper functions
- **`fetch_all(query)`** — runs a SELECT and returns all rows as a list.
- **`fetch_one(query)`** — runs a SELECT and returns the first row.

### CLI command: `flask --app app init-db`
Not a web page. Run once from the terminal to:
1. Execute `sql/schema.sql` — drops all existing tables and recreates them.
2. Execute `sql/seed.sql` — inserts the 6 teams, venues, owners, and sample matches.

---

## 8. ESPN Cricinfo Daily Sync

**Function:** `sync_cricinfo()` in [app.py](../app.py)  
**Runs:** Every day at 06:00 AM IST, automatically, via APScheduler running in the background.

### Step-by-step

```
1. Read CRICINFO_SERIES_ID from .env
2. GET https://hs-consumer-api.espncricinfo.com/v1/pages/series/matches
         ?seriesId=<ID>&type=Results
3. For each finished match in the response:
   a. Look up team1 and team2 by short name (MI, CSK, etc.) → get DB team IDs
   b. Look up venue by city name → get DB venue ID
   c. Parse the match date
   d. Determine the winner from the status string (e.g. "MI won by 5 wickets")
   e. INSERT the match into the `matches` table
      ON CONFLICT (cricinfo_match_id) DO UPDATE
      (so running it twice doesn't create duplicate rows)
4. Commit. Log how many rows were upserted.
```

When a match is inserted by the sync, **Trigger 2 fires automatically**, updating both teams' standings — same as if you'd entered the match manually through the web form.

### Manual trigger (for testing)
```python
python -c "from app import sync_cricinfo; sync_cricinfo()"
```

---

## 9. End-to-End: What Happens When a Match Is Saved

```
User fills match form → clicks Save
        │
        ▼
Flask (app.py /matches/new POST)
  • Reads form values
  • Runs: INSERT INTO matches (...) VALUES (...)
        │
        ▼
PostgreSQL receives the INSERT
  • Saves the row to the matches table
  • Fires trg_update_standings_after_match
        │
        ▼
Trigger: update_standings_after_match()
  • Checks: status = 'completed'? → yes
  • Team 2 won → UPDATE standings: team2 wins+1, points+2, NRR recalculated
                  UPDATE standings: team1 losses+1, NRR recalculated
        │
        ▼
Trigger: trg_warn_low_points (fires after each standings UPDATE)
  • Team has ≥ 8 matches AND points < 14?
  • If yes → INSERT INTO alerts (message, severity='warning')
        │
        ▼
Flask: redirect to dashboard
        │
        ▼
Browser: sees updated standings table instantly
```

No standings calculation happens in Flask. All of it is done by the database itself through triggers and functions.
