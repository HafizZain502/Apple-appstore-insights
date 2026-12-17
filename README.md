# App Store Pricing, Genres and Ratings

**Question.** Do paid apps, some genres, more languages or longer descriptions go with higher App Store ratings? And do those answers still hold once apps that have never been rated are treated properly?

**Why it matters.** A developer choosing a genre or a price point might read a genre's average rating as a sign of unmet demand. That reading only works if the average measures what users think.

**Result.** In this dataset, 929 of 7,197 apps (12.9%) have no ratings at all and are stored with `user_rating = 0`. Counting those zeros as real scores produces most of the headline differences:

| Comparison | All apps | Rated apps only | Apps with 100+ ratings |
|---|---|---|---|
| Free apps, mean rating | 3.377 (n=4,056) | 4.048 (n=3,383) | 4.122 (n=2,660) |
| Paid apps, mean rating | 3.721 (n=3,141) | 4.051 (n=2,885) | 4.191 (n=1,837) |
| Lowest-rated genre (rank 1) | Catalogs, 2.100 (n=10) | Sports, 3.366 (n=101) | Sports, 3.500 (n=67) |
| Book genre, rank from lowest of 23 | 3rd | 23rd (highest) | 20th |

The paid-versus-free gap of 0.34 stars shrinks to 0.003 once unrated apps are excluded. Catalogs and Book look like weak genres only because many of their apps have no ratings. Finance stays near the bottom (2nd lowest) under all three rules, so that one holds up.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/rating-by-review-volume-dark.svg">
  <img alt="Bar chart of average star rating by number of ratings received. Apps with 0 ratings show 0 stars (929 apps). Rated apps average 3.76 for 1-9 ratings, 3.81 for 10-99, 4.00 for 100-999, 4.24 for 1,000-9,999 and 4.29 for 10,000 or more." src="assets/rating-by-review-volume-light.svg" width="720">
</picture>

| Ratings received | Apps | Mean rating |
|---|---|---|
| 0 | 929 | 0.00 (no ratings) |
| 1-9 | 414 | 3.76 |
| 10-99 | 1,357 | 3.81 |
| 100-999 | 1,894 | 4.00 |
| 1,000-9,999 | 1,587 | 4.24 |
| 10,000+ | 1,016 | 4.29 |

## Other checks

- **Languages.** Apps with 10-30 languages average 4.205 among rated apps, against 4.003 for fewer than 10 and 4.089 for more than 30 ([results/languages.csv](results/languages.csv)). The difference is smaller than the all-apps version suggests (4.131 vs 3.368).
- **Description length.** Rated apps with long descriptions (over 1,000 characters) average 4.106, against 3.899 for short ones (under 500). Short descriptions are also far more likely to belong to unrated apps (35.0% vs 6.1%). This is an association. Longer descriptions may simply come from larger, better-maintained apps, so it does not show that writing more text raises ratings.
- **Data quality.** Each of the 7,197 app IDs appears once in `AppleStore.csv` and once across the four description files. The join is one-to-one with no unmatched apps, and the key fields have no missing values ([results/join_cardinality.csv](results/join_cardinality.csv), [results/duplicate_ids.csv](results/duplicate_ids.csv)).

Full genre table under all three rules: [results/genre_sensitivity.csv](results/genre_sensitivity.csv).

## Reproduce

Requires Python 3 (tested on 3.14.6) and the packages in [requirements.txt](requirements.txt). The SQL runs in SQLite from the Python standard library (tested on SQLite 3.53.2).

```bash
pip install -r requirements.txt
python scripts/run_queries.py   # loads the CSVs into build/appstore.sqlite and writes results/*.csv
python scripts/make_chart.py    # redraws the chart in assets/
python -m pytest -q             # 7 tests: a hand-checked fixture plus the counts quoted above
```

- [sql/sqlite/appstore_analysis.sql](sql/sqlite/appstore_analysis.sql) holds the tested queries, one named block each.
- [scripts/build_db.py](scripts/build_db.py) sets the import order: `AppleStore.csv`, then `appleStore_description1.csv` to `appleStore_description4.csv`.
- [sql_queries.sql](sql_queries.sql) is the original exploratory file. It is kept as written and mixes notes with SQL, so it does not run as a single script.

## Method and limits

- **Unit.** One app. `user_rating` is the average star rating across all versions. `rating_count_tot` is the number of ratings behind it.
- **Snapshot.** This is a single snapshot, so nothing here shows change over time. The data has no downloads or revenue, which means "popular genre" can only mean "many apps listed".
- **Price.** It is the list price in USD at the time of the snapshot. Free apps with in-app purchases count as free.
- **Description buckets.** The 500 and 1,000 character cut-offs come from the original analysis and were not tuned.
- **Not causal.** These are descriptive comparisons. None of them shows that changing price, languages or description length would change an app's rating.

## Data and provenance

The five CSV files were committed by the author. Their columns match the public Kaggle dataset "Mobile App Statistics (Apple iOS app store)" by Ramanathan Perumal. The repository does not record the download date or the dataset's licence, so check the source page before reusing the data. The original analysis is the author's SQL exploration in `sql_queries.sql`. The SQLite version, sensitivity checks and tests were added later.
