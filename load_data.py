import csv
from db import get_conn

def load_all_data():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            seasons_added = set()
            owners_added = {}
            venues_added = {}
            
            with open('data/ipl_data.csv', 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    season_year = int(row['season_year'])
                    if season_year not in seasons_added:
                        cur.execute(
                            "INSERT INTO seasons (season_year, title) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                            (season_year, row['season_title'])
                        )
                        seasons_added.add(season_year)
                        print(f"✅ Season: {row['season_title']}")
                    
                    owner_name = row['owner_name']
                    if owner_name not in owners_added:
                        cur.execute(
                            "INSERT INTO owners (owner_name, contact, email) VALUES (%s, %s, %s) RETURNING owner_id",
                            (owner_name, row['owner_contact'], row['owner_email'])
                        )
                        owner_id = cur.fetchone()[0]
                        owners_added[owner_name] = owner_id
                        print(f"✅ Owner: {owner_name}")
                    
                    venue_name = row['venue_name']
                    if venue_name not in venues_added:
                        cur.execute(
                            "INSERT INTO venues (venue_name, city, capacity) VALUES (%s, %s, %s) RETURNING venue_id",
                            (venue_name, row['venue_city'], int(row['venue_capacity']))
                        )
                        venue_id = cur.fetchone()[0]
                        venues_added[venue_name] = venue_id
                        print(f"✅ Venue: {venue_name}")
                    
                    owner_id = owners_added[owner_name]
                    cur.execute(
                        "INSERT INTO teams (team_name, short_name, home_city, captain, coach, owner_id) VALUES (%s, %s, %s, %s, %s, %s)",
                        (row['team_name'], row['short_name'], row['home_city'], row['captain'], row['coach'], owner_id)
                    )
                    print(f"✅ Team: {row['team_name']} ({row['short_name']})")
        
        conn.commit()
        
        print("\n" + "="*60)
        print("✅ ALL DATA LOADED FROM SINGLE CSV!")
        print("="*60)
        print(f"📊 Loaded: {len(seasons_added)} season(s), {len(owners_added)} owner(s), {len(venues_added)} venue(s), 10 teams")
        print("\n🎯 Next: python -c \"from app import sync_cricbuzz; sync_cricbuzz()\"")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    load_all_data()
