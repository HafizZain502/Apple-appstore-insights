"""Draw the README chart and social preview from results/rating_by_review_volume.csv.

Usage: python scripts/make_chart.py   (run scripts/run_queries.py first)
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chart_style  # noqa: E402


def load():
    with open(ROOT / "results" / "rating_by_review_volume.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def draw(fig, ax, t):
    rows = load()
    labels = [r["review_band"] for r in rows]
    values = [float(r["avg_rating"]) for r in rows]
    counts = [int(r["n_apps"]) for r in rows]
    colors = [t["exception"] if lab == "0" else t["accent"] for lab in labels]
    x = range(len(rows))
    ax.bar(x, values, color=colors, width=0.62, zorder=2)
    for i, (v, n) in enumerate(zip(values, counts)):
        if labels[i] != "0":
            ax.text(i, v + 0.08, f"{v:.2f}", ha="center", va="bottom", color=t["ink"], fontsize=12)
        ax.text(i, -0.42, f"n={n:,}", ha="center", va="top", color=t["muted"], fontsize=9)
    ax.plot([-0.31, 0.31], [0.02, 0.02], color=t["exception"], linewidth=3, zorder=3)
    ax.text(0, 0.15, "0.00\nno ratings,\nstored as 0", ha="center", va="bottom",
            color=t["exception"], fontsize=9)
    ax.set_xticks(list(x), labels)
    ax.set_ylim(0, 5)
    ax.set_xlabel("Number of ratings received (all versions)", labelpad=24)
    ax.set_ylabel("Average star rating (0-5)")
    ax.grid(axis="x", visible=False)
    ax.set_title("Ratings rise with review volume;\nunrated apps are stored as 0 stars", pad=12)
    fig.text(0.01, -0.11, "Source: AppleStore.csv, 7,197 iOS apps. Bars show the mean of user_rating per band.",
             color=t["muted"], fontsize=9)


if __name__ == "__main__":
    out = ROOT / "assets"
    chart_style.save_all(draw, out, "rating-by-review-volume")
    chart_style.social_preview(out / "rating-by-review-volume.png", out / "social-preview.png",
                               "App Store Pricing, Genres and Ratings",
                               "SQLite analysis of 7,197 iOS apps: how unrated apps change the rankings")
    print("Wrote", *sorted(p.name for p in out.iterdir()))
