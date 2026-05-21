# Grocery Requirement to IPL Tracker Mapping

## DDL

| Original Concept | IPL Tracker Implementation |
|---|---|
| Products table | `teams` table stores IPL teams. |
| Inventory table | `standings` table stores current points-table state. |
| Transactions table | `matches` table stores match results and updates standings. |
| Constraints | Primary keys, foreign keys, `NOT NULL`, `UNIQUE`, `CHECK`, and defaults are used throughout `sql/schema.sql`. |
| Schema alteration | `ALTER TABLE teams ADD COLUMN`, `DROP COLUMN`, and `ALTER TABLE venues ALTER COLUMN capacity TYPE BIGINT`. |
| Suppliers table | `venues` and `owners` tables represent match venues and team owners. |
| Auto increment | PostgreSQL `GENERATED ALWAYS AS IDENTITY` is used for all primary keys. |

## Joins and Queries

| Required Query | IPL Tracker Query |
|---|---|
| Inner join products and inventory | Inner join `teams` and `standings`. |
| Left join products and inventory | Left join `teams` and `standings`, including teams without standings. |
| Low stock alert | Teams below `playoff_threshold` after 8+ matches. |
| Top 5 best-selling products | Top 5 teams by wins or points. |
| Right join suppliers and products | Right join `matches` and `venues`, showing venues with no matches. |
| Full outer join mismatches | Full outer join `teams` and `standings`. |
| Total revenue per product | Total runs per team across all matches. |
| Never sold in last 30 days | Teams with no match in the last 30 days. |
| Group by having | Venues that have hosted more than one match. |
| Nested query | Team with the highest net run rate. |

All of these are written in `sql/queries.sql`.

## Advanced DBMS Features

| Required Feature | IPL Tracker Implementation |
|---|---|
| View | `team_standings_view` joins `teams` and `standings`. |
| Stored procedure | `create_standing_for_team` and `add_team_with_optional_owner`. |
| Auto inventory row | `trg_create_zero_standing` calls `create_standing_for_team` when a team is inserted. |
| Auto-update inventory after purchase | `trg_update_standings_after_match` updates standings after a match is inserted. |
| Low stock warning | `trg_warn_low_points` inserts an alert row when a team falls below the playoff threshold. |
| Functions | `calculate_simplified_nrr` computes NRR; trigger wrapper functions for each trigger. |

## Flask UI

| UI Requirement | Flask Page |
|---|---|
| Product list page | `/teams` lists IPL teams. |
| Purchase page | `/matches/new` records match results. |
| Low stock page | `/alerts` highlights teams below threshold. |
| Report page | `/reports` shows top teams by points using a bar chart. |
| Import CSV | `/csv` imports teams from CSV. |
| Export CSV | `/export/standings.csv` exports standings. |
