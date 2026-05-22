import csv
from db import get_conn
from datetime import date

def load_matches_from_csv(csv_file='data/ipl_matches_2026.csv'):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT team_id, short_name FROM teams")
            teams = {row[1]: row[0] for row in cur.fetchall()}
            
            cur.execute("SELECT venue_id, venue_name FROM venues")
            venues = {row[1]: row[0] for row in cur.fetchall()}
            
            cur.execute("SELECT season_year FROM seasons ORDER BY season_year DESC LIMIT 1")
            season = cur.fetchone()[0]
            
            synced = 0
            
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    match_num = int(row['match_num'])
                    team1_short = row['team1']
                    team2_short = row['team2']
                    t1_runs = int(row['team1_runs'])
                    t1_wickets = int(row['team1_wickets'])
                    t2_runs = int(row['team2_runs'])
                    t2_wickets = int(row['team2_wickets'])
                    venue_name = row.get('venue', '')
                    
                    t1_id = teams.get(team1_short)
                    t2_id = teams.get(team2_short)
                    
                    if not t1_id or not t2_id:
                        print(f"⚠️  Skipping match {match_num}: Unknown teams {team1_short} vs {team2_short}")
                        continue
                    
                    if t1_runs > t2_runs:
                        winner_id = t1_id
                    elif t2_runs > t1_runs:
                        winner_id = t2_id
                    else:
                        winner_id = None
                    
                    venue_id = venues.get(venue_name)
                    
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
                            season, date.today(), venue_id,
                            t1_id, t2_id,
                            t1_runs, t1_wickets,
                            t2_runs, t2_wickets,
                            winner_id, match_num + 2000,
                        ),
                    )
                    synced += 1
                    print(f"✅ Match {match_num}: {team1_short} {t1_runs}/{t1_wickets} vs {team2_short} {t2_runs}/{t2_wickets}")
        
        conn.commit()
        print(f"\n✅ Loaded {synced} matches!")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    load_matches_from_csv()
