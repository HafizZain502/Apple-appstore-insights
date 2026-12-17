"""Tests for the SQLite version of the App Store analysis.

1. A five-app fixture with hand-computed answers checks the query logic.
2. The real CSV files are checked for the counts quoted in the README.
"""
import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_db import APPS_COLUMNS, build  # noqa: E402
from run_queries import run_all  # noqa: E402


def as_dicts(result):
    cols, rows = result
    return [dict(zip(cols, r)) for r in rows]


@pytest.fixture
def fixture_results(tmp_path):
    # id, price, rating_count_tot, user_rating, prime_genre, lang_num, description length
    apps = [
        (1, 0.0, 0, 0.0, "Games", 1, 100),      # free, unrated
        (2, 0.0, 50, 4.0, "Games", 12, 600),     # free, rated
        (3, 0.0, 500, 5.0, "Books", 40, 1200),   # free, 100+ ratings
        (4, 1.99, 0, 0.0, "Books", 1, 100),      # paid, unrated
        (5, 2.99, 200, 4.5, "Books", 15, 1500),  # paid, 100+ ratings
    ]
    names = [c for c, _ in APPS_COLUMNS]
    with open(tmp_path / "AppleStore.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([""] + names[1:])
        for i, (app_id, price, cnt, rating, genre, lang, _) in enumerate(apps):
            row = dict(row_index=i, id=app_id, track_name=f"App {app_id}", size_bytes=1,
                       currency="USD", price=price, rating_count_tot=cnt, rating_count_ver=0,
                       user_rating=rating, user_rating_ver=0, ver="1", cont_rating="4+",
                       prime_genre=genre, sup_devices_num=1, ipadSc_urls_num=0,
                       lang_num=lang, vpp_lic=1)
            w.writerow([row[n] for n in names])
    for part in range(1, 5):
        with open(tmp_path / f"appleStore_description{part}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "track_name", "size_bytes", "app_desc"])
            for app_id, *_, desc_len in apps:
                if (app_id - 1) % 4 + 1 == part:
                    w.writerow([app_id, f"App {app_id}", 1, "x" * desc_len])
    con = build(tmp_path / "t.sqlite", data_dir=tmp_path)
    return run_all(con)


def test_fixture_paid_vs_free(fixture_results):
    rows = {r["app_type"]: r for r in as_dicts(fixture_results["paid_vs_free"])}
    assert rows["Free"]["n_all"] == 3
    assert rows["Free"]["avg_rating_all"] == pytest.approx(3.0)      # (0+4+5)/3
    assert rows["Free"]["avg_rating_rated"] == pytest.approx(4.5)    # (4+5)/2
    assert rows["Free"]["avg_rating_100plus"] == pytest.approx(5.0)
    assert rows["Paid"]["avg_rating_all"] == pytest.approx(2.25)     # (0+4.5)/2
    assert rows["Paid"]["avg_rating_rated"] == pytest.approx(4.5)


def test_fixture_join_and_duplicates(fixture_results):
    jc = as_dicts(fixture_results["join_cardinality"])[0]
    assert jc == {"apps": 5, "descriptions": 5, "joined_rows": 5, "apps_without_description": 0}
    assert fixture_results["duplicate_ids"][1] == []


def test_fixture_genre_rank_flips(fixture_results):
    rows = {r["prime_genre"]: r for r in as_dicts(fixture_results["genre_sensitivity"])}
    # All apps: Games (0+4)/2=2.0 is lower than Books (5+0+4.5)/3=3.17
    assert rows["Games"]["rank_low_all"] == 1
    # Rated only: Games 4.0 vs Books 4.75, still Games lowest
    assert rows["Games"]["avg_rated"] == pytest.approx(4.0)
    assert rows["Books"]["avg_rated"] == pytest.approx(4.75)
    # 100+ ratings: Games has none, so it gets no rank
    assert rows["Games"]["rank_low_100plus"] is None
    assert rows["Books"]["rank_low_100plus"] == 1


def test_fixture_buckets(fixture_results):
    langs = {r["language_bucket"]: r["n_all"] for r in as_dicts(fixture_results["languages"])}
    assert langs == {"<10 languages": 2, "10-30 languages": 2, ">30 languages": 1}
    desc = {r["description_length_bucket"]: r["n_all"]
            for r in as_dicts(fixture_results["description_length"])}
    assert desc == {"Short (<500 chars)": 2, "Medium (500-1000)": 1, "Long (>1000)": 2}


@pytest.fixture(scope="module")
def real_results(tmp_path_factory):
    con = build(tmp_path_factory.mktemp("real") / "appstore.sqlite")
    return run_all(con)


def test_real_counts_and_join(real_results):
    counts = {r["table_name"]: r for r in as_dicts(real_results["table_counts"])}
    assert counts["AppleStore"]["n_rows"] == 7197
    assert counts["AppleStore"]["n_distinct_ids"] == 7197
    assert counts["applestore_description_combined"]["n_rows"] == 7197
    assert real_results["duplicate_ids"][1] == []
    jc = as_dicts(real_results["join_cardinality"])[0]
    assert jc["joined_rows"] == 7197 and jc["apps_without_description"] == 0


def test_real_unrated_apps_are_zero(real_results):
    ov = as_dicts(real_results["rating_overview"])[0]
    assert ov["unrated_apps"] == 929
    assert ov["unrated_with_zero_rating"] == 929
    assert ov["avg_rating_all"] == pytest.approx(3.527)
    assert ov["avg_rating_rated"] == pytest.approx(4.05)


def test_real_paid_free_gap_shrinks(real_results):
    rows = {r["app_type"]: r for r in as_dicts(real_results["paid_vs_free"])}
    gap_all = rows["Paid"]["avg_rating_all"] - rows["Free"]["avg_rating_all"]
    gap_rated = rows["Paid"]["avg_rating_rated"] - rows["Free"]["avg_rating_rated"]
    assert gap_all == pytest.approx(0.344, abs=1e-3)
    assert abs(gap_rated) < 0.01
