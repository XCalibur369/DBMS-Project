# IPL Season Tracker - Complete Project Explanation

## Table of Contents
1. [Project Overview](#project-overview)
2. [Technology Stack](#technology-stack)
3. [Project Structure](#project-structure)
4. [Database Architecture](#database-architecture)
5. [Application Components](#application-components)
6. [Features Explained](#features-explained)
7. [Setup and Configuration](#setup-and-configuration)
8. [How Everything Works Together](#how-everything-works-together)

---

## Project Overview

This is an **IPL (Indian Premier League) Season Tracker** built as a Database Management System (DBMS) project. It's a web application that tracks IPL cricket matches, team standings, and generates alerts for teams performing poorly.

### What It Does
- Tracks IPL teams, their matches, and standings (points table)
- Automatically updates team standings when matches are completed
- Fetches live match data from ESPN Cricinfo daily
- Generates alerts for teams below playoff threshold
- Provides CSV import/export functionality
- Shows reports and visualizations of team performance

### Original Purpose
This project was originally designed to fulfill grocery store management requirements but has been cleverly mapped to an IPL tracking system. The mapping is:
- **Products** → **Teams**
- **Inventory** → **Standings** (points table)
- **Transactions** → **Matches**
- **Low Stock Alerts** → **Teams Below Playoff Threshold**

---

## Technology Stack

### Backend
- **Python 3.10+**: Programming language
- **Flask 3.0.3**: Web framework for building the application
- **PostgreSQL**: Relational database for storing all data
- **psycopg2-binary 2.9.10**: PostgreSQL adapter for Python

### Additional Libraries
- **python-dotenv 1.0.1**: Loads environment variables from `.env` file
- **APScheduler 3.10.4**: Schedules background tasks (daily Cricinfo sync)
- **requests 2.32.3**: Makes HTTP requests to ESPN Cricinfo API

### Frontend
- HTML templates (Jinja2 templating)
- CSS for styling
- Basic JavaScript for charts

---

## Project Structure

```
ipl-tracker/
│
├── app.py                      # Main Flask application
├── db.py                       # Database connection handler
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (not in repo)
├── .env.example                # Example environment configuration
├── README.md                   # Project documentation
│
├── sql/                        # Database scripts
│   ├── schema.sql              # Table definitions, triggers, functions
│   ├── seed.sql                # Initial data (teams, venues, matches)
│   └── queries.sql             # Example SQL queries
│
├── templates/                  # HTML templates
│   ├── base.html               # Base template with common layout
│   ├── index.html              # Dashboard/home page
│   ├── teams.html              # Teams list page
│   ├── team_detail.html        # Individual team details
│   ├── match_form.html         # Form to add new matches
│   ├── alerts.html             # Low-performing teams alerts
│   ├── reports.html            # Reports with charts
│   └── csv_tools.html          # CSV import/export page
│
├── static/                     # Static files
│   └── styles.css              # Application styles
│
├── data/                       # CSV data files
│   └── teams.csv               # Sample teams data for import
│
└── docs/                       # Documentation
    ├── architecture.md         # Detailed architecture explanation
    └── concept_mapping.md      # Grocery-to-IPL mapping
```

---

## Database Architecture

### Database Normalization

Yes! This database follows **Third Normal Form (3NF)** normalization principles. Let me explain:

#### What is Normalization?

Normalization is the process of organizing database tables to:
- Eliminate data redundancy (duplicate data)
- Ensure data dependencies make sense
- Make the database easier to maintain

#### Normalization Forms in This Project

**1st Normal Form (1NF) ✅**
- All tables have primary keys
- All columns contain atomic (indivisible) values
- No repeating groups or arrays

Example: Instead of storing "team1_name, team2_name" as text in matches, we store `team1_id` and `team2_id` as foreign keys.

**2nd Normal Form (2NF) ✅**
- Meets 1NF requirements
- All non-key columns depend on the entire primary key (no partial dependencies)

Example: In the `matches` table, `venue_id` depends on the entire `match_id`, not just part of it.

**3rd Normal Form (3NF) ✅**
- Meets 2NF requirements
- No transitive dependencies (non-key columns don't depend on other non-key columns)

**Key Normalization Examples:**

**Example 1: Owners Separated from Teams**
```
❌ NOT NORMALIZED (redundant data):
teams table:
team_id | team_name | owner_name           | owner_email
1       | MI        | Reliance Industries  | mi@example.com
2       | CSK       | India Cements Group  | csk@example.com
3       | RCB       | Reliance Industries  | mi@example.com  ← DUPLICATE!

✅ NORMALIZED (3NF):
owners table:
owner_id | owner_name           | email
1        | Reliance Industries  | mi@example.com
2        | India Cements Group  | csk@example.com

teams table:
team_id | team_name | owner_id (FK)
1       | MI        | 1
2       | CSK       | 2
3       | RCB       | 1  ← No duplication, just reference!
```

**Example 2: Venues Separated from Matches**
```
❌ NOT NORMALIZED:
matches table:
match_id | venue_name        | city      | capacity
1        | Wankhede Stadium  | Mumbai    | 33108
2        | Wankhede Stadium  | Mumbai    | 33108  ← DUPLICATE!

✅ NORMALIZED (3NF):
venues table:
venue_id | venue_name        | city    | capacity
1        | Wankhede Stadium  | Mumbai  | 33108

matches table:
match_id | venue_id (FK)
1        | 1
2        | 1  ← No duplication!
```

**Example 3: Standings Separated from Teams**
```
❌ NOT NORMALIZED:
teams table:
team_id | team_name | wins | losses | points
1       | MI        | 5    | 3      | 10

Problem: Standings data (wins, losses, points) changes frequently
         Team data (name) changes rarely
         Mixing them causes unnecessary updates

✅ NORMALIZED (3NF):
teams table:
team_id | team_name
1       | MI

standings table:
team_id (FK) | wins | losses | points
1            | 5    | 3      | 10

Benefit: Can update standings without touching teams table
```

#### Benefits of This Normalization

1. **No Data Redundancy**: Owner information stored once, referenced many times
2. **Update Anomalies Prevented**: Change owner email in one place, affects all teams
3. **Insert Anomalies Prevented**: Can add a venue before any matches are played there
4. **Delete Anomalies Prevented**: Delete a match doesn't delete venue information
5. **Data Integrity**: Foreign keys ensure references are valid

#### Denormalization Decision: Standings Table

Interestingly, the `standings` table is a form of **controlled denormalization**:

```
Could calculate standings on-the-fly from matches:
SELECT team_id, 
       COUNT(*) as matches_played,
       SUM(CASE WHEN winner_team_id = team_id THEN 1 ELSE 0 END) as wins
FROM matches
GROUP BY team_id
```

**Why we store it separately (denormalized):**
- **Performance**: Pre-calculated, no need to aggregate thousands of matches
- **Triggers maintain it**: Automatically kept in sync, so no data integrity issues
- **Simplicity**: Queries are much simpler and faster

This is a **calculated/derived data** pattern - acceptable denormalization when properly maintained.

---

### Tables Overview

The database has **7 main tables**:

#### 1. `seasons`
Stores IPL season information.

**Columns:**
- `season_year` (INT, PRIMARY KEY): Year of the season (e.g., 2026)
- `title` (VARCHAR, UNIQUE): Season name (e.g., "IPL 2026")
- `start_date` (DATE): Season start date
- `end_date` (DATE): Season end date

**Constraints:**
- `end_date` must be ≥ `start_date`

---

#### 2. `owners`
Stores franchise owner information.

**Columns:**
- `owner_id` (INT, AUTO-INCREMENT, PRIMARY KEY)
- `owner_name` (VARCHAR, UNIQUE): Company/person name
- `contact` (VARCHAR): Phone number
- `email` (VARCHAR, UNIQUE): Email address

**Constraints:**
- Email must contain '@' symbol

---

#### 3. `venues`
Stores cricket stadium information.

**Columns:**
- `venue_id` (INT, AUTO-INCREMENT, PRIMARY KEY)
- `venue_name` (VARCHAR, UNIQUE): Stadium name
- `city` (VARCHAR): City location
- `capacity` (BIGINT): Seating capacity
- `contact_email` (VARCHAR, UNIQUE): Contact email

**Constraints:**
- Capacity must be ≥ 0
- Email must contain '@' symbol

---

#### 4. `teams`
Stores IPL franchise information.

**Columns:**
- `team_id` (INT, AUTO-INCREMENT, PRIMARY KEY)
- `team_name` (VARCHAR, UNIQUE): Full team name (e.g., "Mumbai Indians")
- `short_name` (VARCHAR(5), UNIQUE): Abbreviation (e.g., "MI")
- `home_city` (VARCHAR): Home city
- `captain` (VARCHAR): Team captain name
- `coach` (VARCHAR): Coach name
- `owner_id` (INT, FOREIGN KEY → owners): Reference to owner
- `created_at` (TIMESTAMP): When team was added

**Constraints:**
- `short_name` must be 2-5 characters
- If owner is deleted, `owner_id` becomes NULL

**Automatic Behavior:**
- When a team is inserted, a trigger automatically creates a zero-filled row in the `standings` table

---

#### 5. `standings`
Stores current points table for each team.

**Columns:**
- `team_id` (INT, PRIMARY KEY, FOREIGN KEY → teams)
- `matches_played` (INT): Total matches played
- `wins` (INT): Number of wins
- `losses` (INT): Number of losses
- `no_result` (INT): Abandoned/tied matches
- `points` (INT): Total points (Win=2, No Result=1, Loss=0)
- `runs_for` (INT): Total runs scored
- `runs_against` (INT): Total runs conceded
- `net_run_rate` (NUMERIC): Net run rate
- `playoff_threshold` (INT): Points needed for playoffs (default: 14)

**Constraints:**
- `matches_played` must equal `wins + losses + no_result`
- All numeric fields must be ≥ 0

**Automatic Behavior:**
- Updated automatically when a match is completed (via trigger)
- Generates alerts when team falls below playoff threshold

---

#### 6. `matches`
Stores match results.

**Columns:**
- `match_id` (INT, AUTO-INCREMENT, PRIMARY KEY)
- `season_year` (INT, FOREIGN KEY → seasons)
- `match_date` (DATE): When match was played
- `venue_id` (INT, FOREIGN KEY → venues)
- `team1_id` (INT, FOREIGN KEY → teams)
- `team2_id` (INT, FOREIGN KEY → teams)
- `team1_runs` (INT): Runs scored by team 1
- `team1_wickets` (INT): Wickets lost by team 1 (0-10)
- `team2_runs` (INT): Runs scored by team 2
- `team2_wickets` (INT): Wickets lost by team 2 (0-10)
- `winner_team_id` (INT, FOREIGN KEY → teams): Winning team
- `cricinfo_match_id` (BIGINT, UNIQUE): ESPN Cricinfo match ID
- `status` (VARCHAR): One of: scheduled, live, completed, abandoned
- `created_at` (TIMESTAMP): When record was created

**Constraints:**
- `team1_id` must differ from `team2_id`
- `winner_team_id` must be either `team1_id` or `team2_id` (or NULL)
- Wickets must be between 0 and 10

**Automatic Behavior:**
- When a completed match is inserted, a trigger updates both teams' standings

---

#### 7. `alerts`
Stores warning messages for underperforming teams.

**Columns:**
- `alert_id` (INT, AUTO-INCREMENT, PRIMARY KEY)
- `team_id` (INT, FOREIGN KEY → teams)
- `message` (TEXT): Alert description
- `severity` (VARCHAR): One of: info, warning, critical
- `created_at` (TIMESTAMP): When alert was created

**Automatic Behavior:**
- Created automatically when a team falls below playoff threshold after 8+ matches

---

### Database Relationships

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

**Cascade Behaviors:**
- Delete team → standings and alerts are deleted
- Delete owner → team's `owner_id` becomes NULL
- Delete venue → match's `venue_id` becomes NULL

---

### Triggers (Automatic Database Actions)

#### Trigger 1: `trg_create_zero_standing`
**When:** After a new team is inserted  
**What:** Creates a zero-filled standings row for that team  
**Why:** Ensures every team has standings data from day one

#### Trigger 2: `trg_update_standings_after_match`
**When:** After a match is inserted  
**What:** 
- Checks if match is completed or abandoned
- Awards points (Win=2, No Result=1, Loss=0)
- Updates both teams' standings (matches played, wins/losses, runs, NRR)
- Recalculates net run rate

**Why:** Keeps standings automatically synchronized with match results

#### Trigger 3: `trg_warn_low_points`
**When:** After standings are updated  
**What:** If team has played ≥8 matches and points < playoff_threshold, creates an alert  
**Why:** Automatically monitors team performance

---

### Views

The project uses **1 main view**: `team_standings_view`

#### What is a Database View?

A **view** is a virtual table based on a SQL query. It:
- Doesn't store data itself (just the query definition)
- Acts like a table when you query it
- Automatically reflects changes in underlying tables
- Simplifies complex queries
- Provides a consistent interface

#### `team_standings_view`

**Purpose:** Combines team information with their current standings in one convenient query.

**Definition:**
```sql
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
```

**What it does:**
- Joins `teams` table with `standings` table
- Uses LEFT JOIN so all teams appear (even without standings)
- Returns one row per team with complete information

**Why LEFT JOIN?**
- Ensures newly created teams appear even before they have standings
- Without LEFT JOIN, new teams would be invisible until first match
- NULL values for standings columns are handled with COALESCE in queries

**Usage Examples:**

```sql
-- Get all teams with standings (used on dashboard)
SELECT * FROM team_standings_view
ORDER BY points DESC, net_run_rate DESC;

-- Find teams below playoff threshold (used on alerts page)
SELECT * FROM team_standings_view
WHERE points < playoff_threshold AND matches_played >= 8;

-- Get specific team details (used on team detail page)
SELECT * FROM team_standings_view
WHERE team_id = 1;
```

**Where it's used in the application:**

1. **Dashboard (`/`)**: Shows standings table sorted by points
2. **Teams List (`/teams`)**: Displays all teams with their points
3. **Team Detail (`/teams/<id>`)**: Shows individual team's complete info
4. **Alerts Page (`/alerts`)**: Finds teams below playoff threshold
5. **Reports Page (`/reports`)**: Gets top 5 teams by points
6. **CSV Export (`/export/standings.csv`)**: Exports standings data

**Benefits of using this view:**

✅ **Simplicity**: Application code doesn't need to write JOIN every time
✅ **Consistency**: Same data structure everywhere
✅ **Maintainability**: Change JOIN logic once, affects all queries
✅ **Readability**: `SELECT * FROM team_standings_view` is clearer than complex JOIN

**Example without view (verbose):**
```python
# Without view - complex query in Python code
rows = fetch_all("""
    SELECT t.team_id, t.team_name, t.short_name, t.home_city, t.captain,
           s.matches_played, s.wins, s.losses, s.no_result, s.points,
           s.net_run_rate, s.playoff_threshold
    FROM teams t
    LEFT JOIN standings s ON s.team_id = t.team_id
    ORDER BY s.points DESC
""")
```

**Example with view (clean):**
```python
# With view - simple and readable
rows = fetch_all("""
    SELECT * FROM team_standings_view
    ORDER BY points DESC
""")
```

**View vs Table:**

| Aspect | View | Table |
|--------|------|-------|
| Stores data | No (virtual) | Yes (physical) |
| Takes disk space | Minimal | Yes |
| Can be indexed | No | Yes |
| Auto-updates | Yes (always current) | No (must UPDATE) |
| Performance | Depends on query | Fast (direct access) |

**Why not create more views?**

The project could have additional views like:
- `recent_matches_view`: Last 10 matches with team names
- `venue_stats_view`: Venues with match counts
- `team_performance_view`: Win percentages and averages

But it keeps it simple with just one view since:
- Most queries are straightforward
- Over-using views can make debugging harder
- Application-level joins are fine for less frequent queries

---

### Functions

#### `calculate_simplified_nrr(runs_for, runs_against, total_matches)`
Calculates Net Run Rate: `(runs_for - runs_against) / total_matches`  
Returns 0 if no matches played (avoids division by zero)

---

### Stored Procedures

#### `create_standing_for_team(p_team_id)`
Inserts a zero-filled standings row for a team.  
Safe to call multiple times (uses `ON CONFLICT DO NOTHING`)

#### `add_team_with_optional_owner(...)`
Inserts a team with optional owner reference.  
Used in seed data to populate initial teams.

---

## Application Components

### 1. `db.py` - Database Connection

**Purpose:** Provides database connection functionality

**Key Function:**
- `get_conn()`: Returns a PostgreSQL connection using credentials from `.env` file

**Configuration:**
- Reads `DATABASE_URL` from environment variables
- Default: `postgresql://postgres:postgres@localhost:5432/ipl_tracker`

---

### 2. `app.py` - Main Flask Application

This is the heart of the application. It contains:

#### Configuration
- Secret key for session management
- Logging configuration
- Background scheduler for daily Cricinfo sync

#### Helper Functions

**`fetch_all(query, params)`**
- Executes a SELECT query
- Returns all rows as a list of dictionaries

**`fetch_one(query, params)`**
- Executes a SELECT query
- Returns the first row as a dictionary

#### ESPN Cricinfo Integration

**`sync_cricinfo()`**
- Fetches completed IPL matches from ESPN Cricinfo API
- Runs automatically every day at 6:00 AM IST
- Can be triggered manually for testing
- Upserts match data (prevents duplicates using `cricinfo_match_id`)

**How it works:**
1. Reads `CRICINFO_SERIES_ID` from `.env`
2. Makes HTTP GET request to Cricinfo API
3. Parses match data (teams, scores, winner, venue, date)
4. Matches team short names (MI, CSK) to database team IDs
5. Matches venue city to database venue IDs
6. Inserts/updates matches in database
7. Triggers automatically update standings

#### CLI Commands

**`flask --app app init-db`**
- Drops all existing tables
- Recreates tables from `schema.sql`
- Loads seed data from `seed.sql`
- **Warning:** This destroys all existing data!

---

### 3. Routes (Web Pages)

#### `/` - Dashboard (index.html)
**What it shows:**
- Current standings table (sorted by points and NRR)
- Last 8 matches played

**Queries:**
- `team_standings_view` for standings
- `matches` joined with `teams` and `venues` for recent matches

---

#### `/teams` - Teams List (teams.html)
**What it shows:**
- All IPL teams
- Owner information
- Current points and matches played

**Queries:**
- `teams` LEFT JOIN `owners` LEFT JOIN `standings`

---

#### `/teams/<team_id>` - Team Details (team_detail.html)
**What it shows:**
- Complete team information and standings
- Match history for that team

**Queries:**
- `team_standings_view` for team info
- `matches` filtered by team ID for match history

---

#### `/matches/new` - Add Match (match_form.html)
**What it does:**
- GET: Shows form to enter match details
- POST: Saves match to database

**Form fields:**
- Season year
- Match date
- Venue
- Both teams
- Scores (runs and wickets for each team)
- Winner
- Status (scheduled/live/completed/abandoned)

**Validation:**
- Teams must be different
- Winner must be one of the two teams

**Automatic behavior:**
- When match is saved with status "completed", triggers update standings automatically

---

#### `/alerts` - Alerts Page (alerts.html)
**What it shows:**
- Teams below playoff threshold (after 8+ matches)
- Recent alert messages

**Queries:**
- `team_standings_view` filtered by threshold
- `alerts` table (last 30 alerts)

---

#### `/reports` - Reports (reports.html)
**What it shows:**
- Top 5 teams by points
- Bar chart visualization

**Queries:**
- `team_standings_view` ordered by points and NRR

---

#### `/csv` - CSV Tools (csv_tools.html)
**What it does:**
- GET: Shows CSV import form
- POST: Imports teams from uploaded CSV file

**CSV format required:**
- Headers: `team_name`, `short_name`, `home_city`, `captain`, `coach`
- Uses `ON CONFLICT DO NOTHING` to avoid duplicates

---

#### `/export/standings.csv` - Export Standings
**What it does:**
- Generates CSV file of current standings
- Downloads automatically

**CSV includes:**
- Team name, short name, matches played, wins, losses, no result, points, NRR, playoff threshold

---

## Features Explained

### 1. Automatic Standings Updates

**How it works:**
1. User enters a completed match (or Cricinfo sync adds one)
2. Match is inserted into `matches` table
3. Database trigger `trg_update_standings_after_match` fires automatically
4. Trigger reads match result and winner
5. Updates both teams' standings:
   - Increments matches_played
   - Adds wins/losses/no_result
   - Awards points (2 for win, 1 for no result, 0 for loss)
   - Updates runs_for and runs_against
   - Recalculates net_run_rate
6. Another trigger `trg_warn_low_points` checks if team is below threshold
7. If yes, creates an alert

**Result:** Standings are always current without any manual calculation!

---

### 2. Daily ESPN Cricinfo Sync

**Purpose:** Automatically fetch real IPL match results

**Schedule:** Every day at 6:00 AM IST

**Process:**
1. APScheduler runs `sync_cricinfo()` function
2. Function calls Cricinfo API with series ID
3. API returns completed matches
4. For each match:
   - Parse team names, scores, winner, venue, date
   - Look up team IDs and venue ID in database
   - Insert or update match (using `cricinfo_match_id` as unique key)
5. Database triggers update standings automatically

**Configuration:**
- Set `CRICINFO_SERIES_ID` in `.env` file
- Find series ID in Cricinfo URL (e.g., `espncricinfo.com/series/ipl-2026-1449924`)

**Manual trigger:**
```python
from app import sync_cricinfo
sync_cricinfo()
```

---

### 3. Low Points Alerts

**Purpose:** Warn about teams unlikely to make playoffs

**Logic:**
- Playoff threshold: 14 points (configurable per team)
- Alert triggers when:
  - Team has played ≥ 8 matches
  - Team's points < playoff_threshold

**Implementation:**
- Trigger `trg_warn_low_points` runs after every standings update
- Automatically inserts alert into `alerts` table
- Alert includes team name, matches played, severity

**Viewing alerts:**
- Visit `/alerts` page
- Shows both current low-performing teams and alert history

---

### 4. CSV Import/Export

#### Import Teams
**Page:** `/csv`

**Process:**
1. Upload CSV file with columns: `team_name`, `short_name`, `home_city`, `captain`, `coach`
2. Flask reads and validates CSV
3. Inserts teams using `ON CONFLICT DO NOTHING` (skips duplicates)
4. Reports how many teams were imported

**Sample file:** `data/teams.csv`

#### Export Standings
**URL:** `/export/standings.csv`

**Process:**
1. Query `team_standings_view`
2. Generate CSV with all standings data
3. Return as downloadable file

**Alternative (direct PostgreSQL):**
```bash
psql -d ipl_tracker -c "\copy (SELECT * FROM team_standings_view) TO 'standings.csv' CSV HEADER"
```

---

### 5. Net Run Rate Calculation

**Formula:** `(Total Runs Scored - Total Runs Conceded) / Total Matches`

**Implementation:**
- Function: `calculate_simplified_nrr()`
- Called automatically by standings update trigger
- Simplified version (doesn't account for overs, which real IPL NRR does)

**Purpose:** Tiebreaker when teams have equal points

---

## Setup and Configuration

### Prerequisites
- Python 3.10 or higher
- PostgreSQL installed with `createdb` in PATH
- pip (Python package manager)

### Step-by-Step Setup

#### 1. Create Database
```powershell
createdb ipl_tracker
```

#### 2. Configure Environment
```powershell
Copy-Item .env.example .env
```

Edit `.env` file:
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ipl_tracker
FLASK_DEBUG=1
CRICINFO_SERIES_ID=1449924
```

**Finding CRICINFO_SERIES_ID:**
- Go to ESPNcricinfo
- Find current IPL series page
- Look at URL: `espncricinfo.com/series/ipl-2026-XXXXXXX`
- The number at the end is the series ID

#### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

This installs:
- Flask (web framework)
- psycopg2-binary (PostgreSQL driver)
- python-dotenv (environment variables)
- APScheduler (background tasks)
- requests (HTTP client)

#### 4. Initialize Database
```powershell
flask --app app init-db
```

This:
- Drops existing tables (if any)
- Creates all tables with constraints and triggers
- Loads seed data (6 teams, venues, owners, sample matches)

#### 5. Run Application
```powershell
flask --app app run
```

Open browser: `http://127.0.0.1:5000`

---

### Environment Variables

**DATABASE_URL**
- PostgreSQL connection string
- Format: `postgresql://username:password@host:port/database`
- Default: `postgresql://postgres:postgres@localhost:5432/ipl_tracker`

**FLASK_DEBUG**
- `1` = Debug mode (auto-reload, detailed errors)
- `0` = Production mode

**CRICINFO_SERIES_ID**
- ESPN Cricinfo series identifier
- Required for daily match sync
- Find in Cricinfo URL

---

## How Everything Works Together

### Complete Flow: Adding a Match

```
1. User visits /matches/new
   ↓
2. Flask renders match_form.html with teams and venues
   ↓
3. User fills form and clicks Save
   ↓
4. Browser sends POST request to /matches/new
   ↓
5. Flask validates input (teams different, valid winner)
   ↓
6. Flask executes: INSERT INTO matches (...)
   ↓
7. PostgreSQL saves match row
   ↓
8. Trigger: trg_update_standings_after_match fires
   ↓
9. Trigger checks: status = 'completed'? Yes
   ↓
10. Trigger determines winner and points
    ↓
11. Trigger updates team1 standings row
    ↓
12. Trigger: trg_warn_low_points fires for team1
    ↓
13. Trigger checks: matches ≥ 8 AND points < 14? Maybe creates alert
    ↓
14. Trigger updates team2 standings row
    ↓
15. Trigger: trg_warn_low_points fires for team2
    ↓
16. Trigger checks: matches ≥ 8 AND points < 14? Maybe creates alert
    ↓
17. Flask commits transaction
    ↓
18. Flask redirects to / (dashboard)
    ↓
19. Dashboard queries team_standings_view
    ↓
20. User sees updated standings immediately!
```

**Key insight:** Flask only inserts the match. All standings calculations happen automatically in the database through triggers.

---

### Complete Flow: Daily Cricinfo Sync

```
1. APScheduler wakes up at 6:00 AM IST
   ↓
2. Calls sync_cricinfo() function
   ↓
3. Function reads CRICINFO_SERIES_ID from .env
   ↓
4. Makes HTTP GET to Cricinfo API
   ↓
5. API returns JSON with completed matches
   ↓
6. For each match:
   a. Parse team short names (MI, CSK, etc.)
   b. Look up team_id in database
   c. Parse venue city
   d. Look up venue_id in database
   e. Parse match date
   f. Parse scores and winner from status string
   g. INSERT INTO matches ... ON CONFLICT UPDATE
   ↓
7. Each INSERT triggers trg_update_standings_after_match
   ↓
8. Standings are updated automatically
   ↓
9. Alerts are generated if needed
   ↓
10. Function logs: "Cricinfo sync: X match(es) upserted"
   ↓
11. Scheduler sleeps until tomorrow 6:00 AM
```

**Key insight:** The sync runs in the background. Users don't need to do anything. Standings stay current with real IPL results.

---

### Database Constraint Enforcement

**Example 1: Trying to create a match with same team twice**
```sql
INSERT INTO matches (team1_id, team2_id, ...) VALUES (1, 1, ...);
```
**Result:** ERROR - CHECK constraint violation: `team1_id <> team2_id`

**Example 2: Trying to set winner to a team not in the match**
```sql
INSERT INTO matches (team1_id, team2_id, winner_team_id, ...) 
VALUES (1, 2, 3, ...);
```
**Result:** ERROR - CHECK constraint violation: `winner_team_id IN (team1_id, team2_id)`

**Example 3: Trying to set wickets to 11**
```sql
INSERT INTO matches (team1_wickets, ...) VALUES (11, ...);
```
**Result:** ERROR - CHECK constraint violation: `team1_wickets BETWEEN 0 AND 10`

**Example 4: Standings with mismatched totals**
```sql
UPDATE standings SET matches_played=10, wins=5, losses=3, no_result=1;
```
**Result:** ERROR - CHECK constraint violation: `matches_played = wins + losses + no_result` (10 ≠ 9)

---

## Key Design Decisions

### 1. Why Triggers Instead of Application Logic?

**Advantages:**
- **Data integrity:** Standings always match matches, even if data is inserted outside Flask
- **Simplicity:** Flask code is simpler - just INSERT match, database does the rest
- **Performance:** Database calculations are faster than Python
- **Consistency:** No risk of forgetting to update standings

**Trade-offs:**
- Harder to debug (logic is in database, not visible in Python code)
- Requires understanding of PostgreSQL triggers

---

### 2. Why LEFT JOIN in team_standings_view?

**Reason:** Ensures all teams appear even if they have no standings row yet

**Without LEFT JOIN:**
- New team without standings wouldn't appear in views
- Would cause errors in templates

**With LEFT JOIN:**
- All teams always visible
- Missing standings show as NULL (handled with COALESCE in queries)

---

### 3. Why ON CONFLICT in Cricinfo Sync?

**Problem:** Running sync multiple times would create duplicate matches

**Solution:** Use `cricinfo_match_id` as unique key
```sql
INSERT INTO matches (...) VALUES (...)
ON CONFLICT (cricinfo_match_id) DO UPDATE SET ...
```

**Result:** 
- First sync: Inserts match
- Subsequent syncs: Updates existing match (in case scores were corrected)
- No duplicates!

---

### 4. Why Separate standings Table?

**Alternative:** Calculate standings on-the-fly from matches table

**Why separate table is better:**
- **Performance:** Pre-calculated, no need to aggregate matches every time
- **Flexibility:** Can manually adjust standings if needed
- **Simplicity:** Queries are simpler (just SELECT from standings)
- **Extensibility:** Easy to add more stats (e.g., super overs won)

---

## Common Operations

### Add a New Team
```sql
INSERT INTO teams (team_name, short_name, home_city, captain, coach)
VALUES ('Lucknow Super Giants', 'LSG', 'Lucknow', 'KL Rahul', 'Andy Flower');
```
**Result:** Trigger automatically creates standings row with zeros

---

### Record a Match Result
```sql
INSERT INTO matches 
(season_year, match_date, venue_id, team1_id, team2_id, 
 team1_runs, team1_wickets, team2_runs, team2_wickets, 
 winner_team_id, status)
VALUES 
(2026, '2026-04-15', 1, 1, 2, 185, 7, 180, 9, 1, 'completed');
```
**Result:** Trigger automatically updates both teams' standings

---

### View Current Standings
```sql
SELECT * FROM team_standings_view
ORDER BY points DESC, net_run_rate DESC;
```

---

### Find Teams Below Playoff Threshold
```sql
SELECT team_name, matches_played, points, playoff_threshold
FROM team_standings_view
WHERE matches_played >= 8 AND points < playoff_threshold;
```

---

### Get Match History for a Team
```sql
SELECT m.match_date, t1.short_name AS team1, t2.short_name AS team2,
       w.short_name AS winner, m.team1_runs, m.team2_runs
FROM matches m
JOIN teams t1 ON t1.team_id = m.team1_id
JOIN teams t2 ON t2.team_id = m.team2_id
LEFT JOIN teams w ON w.team_id = m.winner_team_id
WHERE m.team1_id = 1 OR m.team2_id = 1
ORDER BY m.match_date DESC;
```

---

## Troubleshooting

### Database Connection Fails
**Error:** `psycopg2.OperationalError: could not connect to server`

**Solutions:**
1. Check PostgreSQL is running: `pg_ctl status`
2. Verify DATABASE_URL in `.env`
3. Test connection: `psql -d ipl_tracker`

---

### Cricinfo Sync Not Working
**Error:** `CRICINFO_SERIES_ID not set; skipping sync`

**Solutions:**
1. Add `CRICINFO_SERIES_ID` to `.env`
2. Find correct series ID from Cricinfo URL
3. Test manually: `python -c "from app import sync_cricinfo; sync_cricinfo()"`

---

### Standings Not Updating
**Possible causes:**
1. Match status is not 'completed' (trigger only fires for completed/abandoned)
2. Trigger was accidentally dropped (re-run `flask --app app init-db`)
3. Transaction was rolled back (check for errors in Flask logs)

**Debug:**
```sql
-- Check if trigger exists
SELECT tgname FROM pg_trigger WHERE tgname = 'trg_update_standings_after_match';

-- Manually trigger standings update
UPDATE standings SET ... WHERE team_id = 1;
```

---

### CSV Import Fails
**Error:** `CSV must contain team_name, short_name, home_city, captain, and coach`

**Solutions:**
1. Check CSV has correct headers (exact spelling)
2. Ensure CSV is UTF-8 encoded
3. Remove BOM if present (file should start with column names, not special characters)

---

## Future Enhancements

### Possible Additions
1. **Player Management:** Add players table with stats
2. **User Authentication:** Login system for admins
3. **Predictions:** Let users predict match winners
4. **Live Scores:** Real-time score updates during matches
5. **Advanced NRR:** Calculate proper NRR using overs faced
6. **Match Commentary:** Store ball-by-ball data
7. **Team Comparison:** Side-by-side team statistics
8. **Historical Data:** Multiple seasons with year-over-year comparisons
9. **Mobile App:** React Native or Flutter app
10. **API:** REST API for external integrations

---

## Summary

This IPL Season Tracker is a well-architected database application that demonstrates:

✅ **Relational Database Design:** Proper normalization, foreign keys, constraints  
✅ **Triggers & Automation:** Automatic standings updates and alerts  
✅ **Views & Functions:** Reusable database logic  
✅ **Web Application:** Flask-based UI with forms and reports  
✅ **External API Integration:** Daily Cricinfo sync  
✅ **Data Import/Export:** CSV functionality  
✅ **Real-world Mapping:** Grocery store requirements → IPL tracker

The key innovation is using database triggers to automatically maintain standings, making the application logic simple and ensuring data consistency.
