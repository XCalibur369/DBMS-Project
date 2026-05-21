INSERT INTO seasons (season_year, title, start_date, end_date)
VALUES (2026, 'IPL 2026', '2026-03-20', '2026-05-31');

INSERT INTO owners (owner_name, contact, email) VALUES
('Reliance Industries', '02235555000', 'mi@example.com'),
('India Cements Group', '04428520000', 'csk@example.com'),
('Royal Challengers Sports', '08041115000', 'rcb@example.com'),
('Knight Riders Sports', '03322480000', 'kkr@example.com'),
('GMR Group', '01142532600', 'dc@example.com'),
('Sun TV Network', '04444676767', 'srh@example.com');

INSERT INTO venues (venue_name, city, capacity, contact_email) VALUES
('Wankhede Stadium', 'Mumbai', 33108, 'wankhede@example.com'),
('M. A. Chidambaram Stadium', 'Chennai', 50000, 'chepauk@example.com'),
('M. Chinnaswamy Stadium', 'Bengaluru', 40000, 'chinnaswamy@example.com'),
('Eden Gardens', 'Kolkata', 68000, 'eden@example.com'),
('Arun Jaitley Stadium', 'Delhi', 41842, 'delhi@example.com'),
('Rajiv Gandhi International Stadium', 'Hyderabad', 55000, 'hyderabad@example.com');

CALL add_team_with_optional_owner('Mumbai Indians', 'MI', 'Mumbai', 'Hardik Pandya', 'Mark Boucher', 1);
CALL add_team_with_optional_owner('Chennai Super Kings', 'CSK', 'Chennai', 'Ruturaj Gaikwad', 'Stephen Fleming', 2);
CALL add_team_with_optional_owner('Royal Challengers Bengaluru', 'RCB', 'Bengaluru', 'Rajat Patidar', 'Andy Flower', 3);
CALL add_team_with_optional_owner('Kolkata Knight Riders', 'KKR', 'Kolkata', 'Shreyas Iyer', 'Chandrakant Pandit', 4);
CALL add_team_with_optional_owner('Delhi Capitals', 'DC', 'Delhi', 'Axar Patel', 'Hemang Badani', 5);
CALL add_team_with_optional_owner('Sunrisers Hyderabad', 'SRH', 'Hyderabad', 'Pat Cummins', 'Daniel Vettori', 6);

INSERT INTO matches
    (season_year, match_date, venue_id, team1_id, team2_id, team1_runs, team1_wickets, team2_runs, team2_wickets, winner_team_id, status)
VALUES
(2026, '2026-03-21', 1, 1, 2, 178, 6, 181, 5, 2, 'completed'),
(2026, '2026-03-22', 3, 3, 4, 206, 7, 201, 8, 3, 'completed'),
(2026, '2026-03-23', 6, 6, 5, 191, 5, 176, 9, 6, 'completed'),
(2026, '2026-03-25', 2, 2, 3, 165, 8, 169, 4, 3, 'completed'),
(2026, '2026-03-26', 4, 4, 1, 155, 9, 158, 6, 1, 'completed'),
(2026, '2026-03-28', 5, 5, 2, 149, 7, 151, 6, 2, 'completed');
