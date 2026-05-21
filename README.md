# IPL Season Tracker DBMS Project

A PostgreSQL + Flask DBMS project that maps the original grocery-store requirements to an IPL season tracker.

## Features

- PostgreSQL DDL with primary keys, foreign keys, `NOT NULL`, `UNIQUE`, `CHECK`, defaults, and identity columns.
- Schema alteration examples: add column, drop column, and change data type.
- IPL tables for teams, standings, venues, player roles, players, matches, player stats, users, predictions, and alerts.
- Triggers for automatic standings rows, standings updates after completed matches, low-points alerts, and fan loyalty points.
- View, functions, stored procedure, joins, nested queries, `GROUP BY`, `HAVING`, and CSV import/export examples.
- Flask UI for team list, match entry, low-stock-style alerts, reports with bar charts, and CSV import/export.

## Setup

**Prerequisites:** Python 3.10+, PostgreSQL (with `createdb` in PATH).

1. Create the database:

   ```powershell
   createdb ipl_tracker
   ```

2. Copy and configure the environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env` if your PostgreSQL credentials differ, and set `CRICINFO_SERIES_ID`
   to the current IPL series ID (find it in the ESPNcricinfo URL — the number at
   the end of the series slug, e.g. `espncricinfo.com/series/ipl-2026-1234567`).

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Create all tables and load seed data:

   ```powershell
   flask --app app init-db
   ```

   > **Warning:** this drops and recreates all tables.

5. Run the app:

   ```powershell
   flask --app app run
   ```

   Open `http://127.0.0.1:5000`.

## Live data sync

The app polls ESPN Cricinfo once a day at 06:00 IST and upserts completed match
results into the `matches` table (keyed on `cricinfo_match_id`).  
Set `CRICINFO_SERIES_ID` in `.env` to the current IPL series ID for live sync.
You can also trigger a manual sync from a Python shell:

```python
from app import sync_cricinfo
sync_cricinfo()
```

## CSV Import and Export

Sample CSV files live in `data/`.

Import teams from CSV through the UI at `/csv`, or directly with:

```powershell
psql -d ipl_tracker -c "\copy teams(team_name, short_name, home_city, captain, coach, owner_id) FROM 'data/teams.csv' CSV HEADER"
```

Export standings from the UI at `/export/standings.csv`, or directly with:

```powershell
psql -d ipl_tracker -c "\copy (SELECT * FROM team_standings_view) TO 'data/standings_export.csv' CSV HEADER"
```

