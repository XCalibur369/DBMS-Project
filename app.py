import logging
import os
import time
from datetime import date, datetime

import requests
from bs4 import BeautifulSoup
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, flash, redirect, render_template, request, Response, url_for
from psycopg2.extras import DictCursor

from db import get_conn


app = Flask(__name__)
app.secret_key = "ipl-tracker-dev-secret"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def sync_ipl_matches():
    logging.info("Starting IPL website scraping sync...")
    
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("SELECT team_id, short_name, team_name FROM teams")
            teams_by_short = {r["short_name"]: r["team_id"] for r in cur.fetchall()}

            cur.execute("SELECT venue_id, city, venue_name FROM venues")
            venues_by_name = {r["venue_name"].lower(): r["venue_id"] for r in cur.fetchall()}

            cur.execute("SELECT season_year FROM seasons ORDER BY season_year DESC LIMIT 1")
            row = cur.fetchone()
            if not row:
                logging.warning("No season in DB; run 'flask --app app init-db' first")
                return
            current_season = row["season_year"]

        import re
        
        url = "https://www.iplt20.com/matches/results"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }
        
        logging.info(f"Fetching {url}...")
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.content, 'html.parser')
        full_text = soup.get_text()
        
        match_pattern = r'MATCH\s+(\d+)\s+.*?([A-Z]{2,4})\s+(\d+)(?:/(\d+))?\s+\([\d.]+\s+OV\s*\)\s+([A-Z]{2,4})\s+(\d+)(?:/(\d+))?'
        matches = re.findall(match_pattern, full_text, re.DOTALL)
        
        if not matches:
            logging.warning("No IPL 2026 matches found on page")
            logging.info(f"Page text sample: {full_text[:500]}")
            return
        
        logging.info(f"Found {len(matches)} IPL 2026 matches")
        
        synced = 0
        
        with conn.cursor() as cur:
            for match_data in matches:
                try:
                    match_num, team1_short, t1_runs, t1_wickets_str, team2_short, t2_runs, t2_wickets_str = match_data
                    
                    t1_wickets = int(t1_wickets_str) if t1_wickets_str else 10
                    t2_wickets = int(t2_wickets_str) if t2_wickets_str else 10
                    
                    t1_id = teams_by_short.get(team1_short)
                    t2_id = teams_by_short.get(team2_short)
                    
                    if not t1_id or not t2_id:
                        logging.warning(f"Teams not in DB: {team1_short} vs {team2_short}")
                        continue
                    
                    t1_score = int(t1_runs)
                    t2_score = int(t2_runs)
                    
                    if t1_score > t2_score:
                        winner_id = t1_id
                    elif t2_score > t1_score:
                        winner_id = t2_id
                    else:
                        winner_id = None
                    
                    venue_id = None
                    for venue_name, vid in venues_by_name.items():
                        if venue_name in full_text.lower():
                            venue_id = vid
                            break
                    
                    match_date = date.today()
                    
                    match_id = int(match_num) + 2000
                    
                    cur.execute(
                        """
                        INSERT INTO matches
                            (season_year, match_date, venue_id,
                             team1_id, team2_id,
                             team1_runs, team1_wickets,
                             team2_runs, team2_wickets,
                             winner_team_id, status, cricinfo_match_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'completed', %s)
                        ON CONFLICT (cricinfo_match_id) DO UPDATE SET
                            team1_runs     = EXCLUDED.team1_runs,
                            team1_wickets  = EXCLUDED.team1_wickets,
                            team2_runs     = EXCLUDED.team2_runs,
                            team2_wickets  = EXCLUDED.team2_wickets,
                            winner_team_id = EXCLUDED.winner_team_id
                        """,
                        (
                            current_season, match_date, venue_id,
                            t1_id, t2_id,
                            t1_score, t1_wickets,
                            t2_score, t2_wickets,
                            winner_id, match_id,
                        ),
                    )
                    synced += cur.rowcount
                    logging.info(f"✅ Match {match_num}: {team1_short} {t1_score}/{t1_wickets} vs {team2_short} {t2_score}/{t2_wickets}")
                    
                except Exception as e:
                    logging.error(f"Error processing match: {e}")
                    continue
        
        conn.commit()
        logging.info(f"✅ IPL sync: {synced} match(es) upserted")
        
    except Exception as exc:
        conn.rollback()
        logging.error(f"IPL scraping failed: {exc}")
    finally:
        conn.close()


def parse_score(score_text):
    try:
        if '/' in score_text:
            parts = score_text.split('/')
            runs = int(parts[0].strip())
            wickets = int(parts[1].strip())
            return runs, min(wickets, 10)
        else:
            runs = int(score_text.strip())
            return runs, 10
    except:
        return 0, 0


def sync_cricinfo():
    sync_ipl_matches()


_is_werkzeug_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
_is_production = os.environ.get("FLASK_DEBUG", "0") != "1"

if _is_werkzeug_child or _is_production:
    _scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    _scheduler.add_job(sync_ipl_matches, "cron", hour=6, minute=0, id="cricbuzz_daily")
    _scheduler.start()


@app.cli.command("init-db")
def init_db():
    import click
    base = os.path.dirname(os.path.abspath(__file__))
    conn = get_conn()
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            for fname in ("schema.sql", "seed.sql"):
                path = os.path.join(base, "sql", fname)
                click.echo(f"  Running {fname} ...")
                with open(path) as f:
                    sql_content = f.read().strip()
                    sql_lines = [line for line in sql_content.split('\n') if line.strip() and not line.strip().startswith('--')]
                    
                    if sql_lines:
                        cur.execute(sql_content)
                    else:
                        click.echo(f"  Skipped {fname} (empty or comments only)")
        click.echo("Database initialized.")
        click.echo("\nNext step: python load_data.py")
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        raise
    finally:
        conn.close()


def fetch_all(query, params=None):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(query, params or ())
            return cur.fetchall()


def fetch_one(query, params=None):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute(query, params or ())
            return cur.fetchone()


@app.route("/")
def index():
    standings = fetch_all(
        """
        SELECT *
        FROM team_standings_view
        ORDER BY points DESC, net_run_rate DESC, team_name
        """
    )
    recent_matches = fetch_all(
        """
        SELECT m.match_id, m.match_date, m.status,
               t1.short_name AS team1, t2.short_name AS team2,
               w.short_name AS winner,
               m.team1_runs, m.team1_wickets, m.team2_runs, m.team2_wickets,
               v.venue_name
        FROM matches m
        JOIN teams t1 ON t1.team_id = m.team1_id
        JOIN teams t2 ON t2.team_id = m.team2_id
        LEFT JOIN teams w ON w.team_id = m.winner_team_id
        LEFT JOIN venues v ON v.venue_id = m.venue_id
        ORDER BY m.match_date DESC, m.match_id DESC
        LIMIT 8
        """
    )
    return render_template("index.html", standings=standings, recent_matches=recent_matches)


@app.route("/teams")
def teams():
    rows = fetch_all(
        """
        SELECT t.team_id, t.team_name, t.short_name, t.home_city, t.captain, t.coach,
               COALESCE(o.owner_name, 'Unassigned') AS owner_name,
               COALESCE(s.points, 0) AS points,
               COALESCE(s.matches_played, 0) AS matches_played
        FROM teams t
        LEFT JOIN owners o ON o.owner_id = t.owner_id
        LEFT JOIN standings s ON s.team_id = t.team_id
        ORDER BY t.team_name
        """
    )
    return render_template("teams.html", teams=rows)


@app.route("/teams/<int:team_id>")
def team_detail(team_id):
    team = fetch_one(
        """
        SELECT *
        FROM team_standings_view
        WHERE team_id = %s
        """,
        (team_id,),
    )
    if team is None:
        flash("Team not found.", "error")
        return redirect(url_for("teams"))

    matches = fetch_all(
        """
        SELECT m.match_date, t1.short_name AS team1, t2.short_name AS team2,
               w.short_name AS winner, m.team1_runs, m.team2_runs, m.status
        FROM matches m
        JOIN teams t1 ON t1.team_id = m.team1_id
        JOIN teams t2 ON t2.team_id = m.team2_id
        LEFT JOIN teams w ON w.team_id = m.winner_team_id
        WHERE m.team1_id = %s OR m.team2_id = %s
        ORDER BY m.match_date DESC
        """,
        (team_id, team_id),
    )
    return render_template("team_detail.html", team=team, matches=matches)


@app.route("/matches/new", methods=["GET", "POST"])
def new_match():
    teams_list = fetch_all("SELECT team_id, team_name, short_name FROM teams ORDER BY team_name")
    venues = fetch_all("SELECT venue_id, venue_name, city FROM venues ORDER BY venue_name")

    if request.method == "POST":
        team1_id = int(request.form["team1_id"])
        team2_id = int(request.form["team2_id"])
        winner_raw = request.form.get("winner_team_id") or None
        winner_team_id = int(winner_raw) if winner_raw else None
        status = request.form["status"]

        if team1_id == team2_id:
            flash("A match needs two different teams.", "error")
            return redirect(url_for("new_match"))

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO matches
                            (season_year, match_date, venue_id, team1_id, team2_id,
                             team1_runs, team1_wickets, team2_runs, team2_wickets,
                             winner_team_id, status)
                        VALUES
                            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            int(request.form["season_year"]),
                            request.form["match_date"],
                            int(request.form["venue_id"]),
                            team1_id,
                            team2_id,
                            int(request.form["team1_runs"]),
                            int(request.form["team1_wickets"]),
                            int(request.form["team2_runs"]),
                            int(request.form["team2_wickets"]),
                            winner_team_id,
                            status,
                        ),
                    )
            flash("Match saved. Completed matches automatically update the standings.", "success")
            return redirect(url_for("index"))
        except Exception as exc:
            flash(str(exc), "error")

    return render_template("match_form.html", teams=teams_list, venues=venues)


@app.route("/alerts")
def alerts():
    low_teams = fetch_all(
        """
        SELECT *
        FROM team_standings_view
        WHERE points < playoff_threshold AND matches_played >= 8
        ORDER BY points, net_run_rate
        """
    )
    alert_rows = fetch_all(
        """
        SELECT a.alert_id, a.message, a.severity, a.created_at,
               t.team_name
        FROM alerts a
        LEFT JOIN teams t ON t.team_id = a.team_id
        ORDER BY a.created_at DESC
        LIMIT 30
        """
    )
    return render_template("alerts.html", low_teams=low_teams, alerts=alert_rows)


@app.route("/reports")
def reports():
    top_teams = fetch_all(
        """
        SELECT team_name, points, wins, net_run_rate
        FROM team_standings_view
        ORDER BY points DESC, net_run_rate DESC
        LIMIT 5
        """
    )
    return render_template("reports.html", top_teams=top_teams)


@app.route("/csv", methods=["GET", "POST"])
def csv_tools():
    if request.method == "POST":
        uploaded = request.files.get("teams_csv")
        if not uploaded or uploaded.filename == "":
            flash("Choose a teams CSV file first.", "error")
            return redirect(url_for("csv_tools"))

        text = uploaded.stream.read().decode("utf-8-sig").splitlines()
        import csv

        reader = csv.DictReader(text)
        required = {"team_name", "short_name", "home_city", "captain", "coach"}
        if not required.issubset(reader.fieldnames or []):
            flash("CSV must contain team_name, short_name, home_city, captain, and coach.", "error")
            return redirect(url_for("csv_tools"))

        inserted = 0
        with get_conn() as conn:
            with conn.cursor() as cur:
                for row in reader:
                    cur.execute(
                        """
                        INSERT INTO teams (team_name, short_name, home_city, captain, coach)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (team_name) DO NOTHING
                        """,
                        (
                            row["team_name"],
                            row["short_name"],
                            row["home_city"],
                            row["captain"],
                            row["coach"],
                        ),
                    )
                    inserted += cur.rowcount
        flash(f"Imported {inserted} new team(s).", "success")
        return redirect(url_for("csv_tools"))

    return render_template("csv_tools.html")


@app.route("/export/standings.csv")
def export_standings():
    rows = fetch_all(
        """
        SELECT team_name, short_name, matches_played, wins, losses, no_result,
               points, net_run_rate
        FROM team_standings_view
        ORDER BY points DESC, net_run_rate DESC
        """
    )
    import csv
    import io

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "team_name",
            "short_name",
            "matches_played",
            "wins",
            "losses",
            "no_result",
            "points",
            "net_run_rate",
        ]
    )
    for row in rows:
        writer.writerow([row[col] for col in row.keys()])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=ipl_standings.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True)
