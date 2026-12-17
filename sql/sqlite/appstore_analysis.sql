-- App Store pricing, genres and ratings: tested SQLite version.
-- Dialect: SQLite 3 (tested on 3.53.2). Original exploratory file: ../../sql_queries.sql
-- Run with: python scripts/run_queries.py  (builds the tables first with scripts/build_db.py)
-- Each block starts with "-- name: <id>". Results are written to results/<id>.csv.
--
-- Unit of analysis: one app (id). AppleStore has one row per app.
-- user_rating is the all-versions average star rating (0-5). Apps with no ratings
-- (rating_count_tot = 0) are stored with user_rating = 0, which is not a real score.
-- Several queries therefore report three populations side by side:
--   all apps | rated apps (rating_count_tot > 0) | apps with at least 100 ratings.

-- name: combine_descriptions
DROP TABLE IF EXISTS applestore_description_combined;
CREATE TABLE applestore_description_combined AS
SELECT * FROM appleStore_description1
UNION ALL SELECT * FROM appleStore_description2
UNION ALL SELECT * FROM appleStore_description3
UNION ALL SELECT * FROM appleStore_description4;

-- name: table_counts
SELECT 'AppleStore' AS table_name, COUNT(*) AS n_rows, COUNT(DISTINCT id) AS n_distinct_ids
FROM AppleStore
UNION ALL
SELECT 'applestore_description_combined', COUNT(*), COUNT(DISTINCT id)
FROM applestore_description_combined;

-- name: duplicate_ids
-- Any id that appears more than once in either table (expected: no rows).
SELECT 'AppleStore' AS table_name, id, COUNT(*) AS n
FROM AppleStore GROUP BY id HAVING COUNT(*) > 1
UNION ALL
SELECT 'applestore_description_combined', id, COUNT(*)
FROM applestore_description_combined GROUP BY id HAVING COUNT(*) > 1;

-- name: join_cardinality
-- If the join is one-to-one, joined_rows = apps = descriptions and nothing is unmatched.
SELECT
  (SELECT COUNT(*) FROM AppleStore) AS apps,
  (SELECT COUNT(*) FROM applestore_description_combined) AS descriptions,
  (SELECT COUNT(*) FROM AppleStore a JOIN applestore_description_combined b ON a.id = b.id) AS joined_rows,
  (SELECT COUNT(*) FROM AppleStore a
     WHERE NOT EXISTS (SELECT 1 FROM applestore_description_combined b WHERE b.id = a.id)) AS apps_without_description;

-- name: missing_values
SELECT
  SUM(track_name IS NULL OR track_name = '') AS missing_track_name,
  SUM(user_rating IS NULL) AS missing_user_rating,
  SUM(prime_genre IS NULL OR prime_genre = '') AS missing_prime_genre,
  (SELECT SUM(app_desc IS NULL OR app_desc = '') FROM applestore_description_combined) AS missing_app_desc
FROM AppleStore;

-- name: rating_overview
SELECT COUNT(*) AS apps,
       SUM(rating_count_tot = 0) AS unrated_apps,
       SUM(rating_count_tot = 0 AND user_rating = 0) AS unrated_with_zero_rating,
       MIN(user_rating) AS min_rating,
       MAX(user_rating) AS max_rating,
       ROUND(AVG(user_rating), 3) AS avg_rating_all,
       ROUND(AVG(CASE WHEN rating_count_tot > 0 THEN user_rating END), 3) AS avg_rating_rated
FROM AppleStore;

-- name: apps_per_genre
SELECT prime_genre, COUNT(*) AS n_apps
FROM AppleStore
GROUP BY prime_genre
ORDER BY n_apps DESC, prime_genre;

-- name: paid_vs_free
SELECT CASE WHEN price > 0 THEN 'Paid' ELSE 'Free' END AS app_type,
       COUNT(*) AS n_all,
       ROUND(AVG(user_rating), 3) AS avg_rating_all,
       SUM(rating_count_tot > 0) AS n_rated,
       ROUND(AVG(CASE WHEN rating_count_tot > 0 THEN user_rating END), 3) AS avg_rating_rated,
       SUM(rating_count_tot >= 100) AS n_100plus,
       ROUND(AVG(CASE WHEN rating_count_tot >= 100 THEN user_rating END), 3) AS avg_rating_100plus
FROM AppleStore
GROUP BY app_type
ORDER BY app_type;

-- name: languages
-- The original label '10<languages' meant "fewer than 10 languages".
SELECT CASE WHEN lang_num < 10 THEN '<10 languages'
            WHEN lang_num BETWEEN 10 AND 30 THEN '10-30 languages'
            ELSE '>30 languages' END AS language_bucket,
       COUNT(*) AS n_all,
       ROUND(AVG(user_rating), 3) AS avg_rating_all,
       SUM(rating_count_tot > 0) AS n_rated,
       ROUND(AVG(CASE WHEN rating_count_tot > 0 THEN user_rating END), 3) AS avg_rating_rated
FROM AppleStore
GROUP BY language_bucket
ORDER BY avg_rating_all DESC;

-- name: genre_sensitivity
-- Genre average rating and rank (1 = lowest) under three inclusion rules.
WITH g AS (
  SELECT prime_genre,
         COUNT(*) AS n_all,
         AVG(user_rating) AS avg_all,
         SUM(rating_count_tot > 0) AS n_rated,
         AVG(CASE WHEN rating_count_tot > 0 THEN user_rating END) AS avg_rated,
         SUM(rating_count_tot >= 100) AS n_100plus,
         AVG(CASE WHEN rating_count_tot >= 100 THEN user_rating END) AS avg_100plus
  FROM AppleStore
  GROUP BY prime_genre
)
SELECT prime_genre,
       n_all, ROUND(avg_all, 3) AS avg_all,
       RANK() OVER (ORDER BY avg_all) AS rank_low_all,
       n_rated, ROUND(avg_rated, 3) AS avg_rated,
       RANK() OVER (ORDER BY avg_rated) AS rank_low_rated,
       n_100plus, ROUND(avg_100plus, 3) AS avg_100plus,
       CASE WHEN avg_100plus IS NULL THEN NULL
            ELSE RANK() OVER (ORDER BY avg_100plus IS NULL, avg_100plus) END AS rank_low_100plus
FROM g
ORDER BY avg_all, prime_genre;

-- name: description_length
-- Association only: longer descriptions may come from larger, better-funded apps.
SELECT CASE WHEN LENGTH(b.app_desc) < 500 THEN 'Short (<500 chars)'
            WHEN LENGTH(b.app_desc) BETWEEN 500 AND 1000 THEN 'Medium (500-1000)'
            ELSE 'Long (>1000)' END AS description_length_bucket,
       COUNT(*) AS n_all,
       ROUND(AVG(a.user_rating), 3) AS avg_rating_all,
       SUM(a.rating_count_tot > 0) AS n_rated,
       ROUND(AVG(CASE WHEN a.rating_count_tot > 0 THEN a.user_rating END), 3) AS avg_rating_rated,
       ROUND(1.0 * SUM(a.rating_count_tot = 0) / COUNT(*), 3) AS share_unrated
FROM AppleStore AS a
JOIN applestore_description_combined AS b ON a.id = b.id
GROUP BY description_length_bucket
ORDER BY avg_rating_all DESC;

-- name: rating_by_review_volume
-- Average star rating by number of ratings received (the chart in the README).
SELECT CASE WHEN rating_count_tot = 0 THEN '0'
            WHEN rating_count_tot < 10 THEN '1-9'
            WHEN rating_count_tot < 100 THEN '10-99'
            WHEN rating_count_tot < 1000 THEN '100-999'
            WHEN rating_count_tot < 10000 THEN '1k-9.9k'
            ELSE '10k+' END AS review_band,
       MIN(rating_count_tot) AS band_min,
       COUNT(*) AS n_apps,
       ROUND(AVG(user_rating), 3) AS avg_rating
FROM AppleStore
GROUP BY review_band
ORDER BY band_min;
