"""Shared chart theme (light/dark) used by make_chart.py.

Palette tokens are identical across the portfolio. SVG text is converted to
paths so the files never depend on web fonts.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

THEMES = {
    "light": dict(surface="#FBFAF7", ink="#1B1F24", muted="#5B636D", grid="#E4E1DA",
                  accent="#0F766E", exception="#B4532A", neutral="#8A939C"),
    "dark": dict(surface="#1C2025", ink="#E9ECEF", muted="#A3ACB6", grid="#30363D",
                 accent="#2DD4BF", exception="#F08A5D", neutral="#7D8792"),
}


def apply(theme_name):
    t = THEMES[theme_name]
    plt.rcParams.update({
        "svg.fonttype": "path",
        "svg.hashsalt": "portfolio",  # stable SVG ids between runs
        "font.family": "DejaVu Sans",
        "font.size": 12,
        "figure.facecolor": t["surface"],
        "axes.facecolor": t["surface"],
        "savefig.facecolor": t["surface"],
        "axes.edgecolor": t["grid"],
        "axes.labelcolor": t["muted"],
        "axes.titlecolor": t["ink"],
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": t["grid"],
        "grid.linewidth": 0.8,
        "xtick.color": t["muted"],
        "ytick.color": t["muted"],
        "text.color": t["ink"],
        "legend.frameon": False,
        "legend.labelcolor": t["ink"],
    })
    return t


def save_all(draw, out_dir, name, size=(7.2, 4.6)):
    """draw(fig, ax, theme) renders one chart. Writes name-light.svg,
    name-dark.svg and name.png (light, 2x)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {"Date": None}
    for theme_name in ("light", "dark"):
        with plt.rc_context():
            t = apply(theme_name)
            fig, ax = plt.subplots(figsize=size)
            draw(fig, ax, t)
            fig.savefig(out_dir / f"{name}-{theme_name}.svg", metadata=meta, bbox_inches="tight")
            if theme_name == "light":
                fig.savefig(out_dir / f"{name}.png", dpi=200, bbox_inches="tight",
                            metadata={"Software": None})
            plt.close(fig)


def social_preview(png_path, out_path, title, subtitle):
    """1280x640 card: wrapped title on the left, the real light chart PNG on the right."""
    import textwrap

    import matplotlib.image as mpimg

    with plt.rc_context():
        t = apply("light")
        fig = plt.figure(figsize=(12.8, 6.4), dpi=100)
        fig.text(0.04, 0.84, textwrap.fill(title, 18), fontsize=30, fontweight="bold",
                 color=t["ink"], va="top", linespacing=1.15)
        fig.text(0.04, 0.50, textwrap.fill(subtitle, 30), fontsize=15, color=t["muted"],
                 va="top", linespacing=1.3)
        fig.add_artist(plt.Line2D([0.04, 0.12], [0.88, 0.88], color=t["accent"], linewidth=5))
        img = mpimg.imread(png_path)
        h, w = img.shape[:2]
        box_l, box_b, box_w, box_h = 0.37, 0.05, 0.61, 0.90
        scale = min(box_w * 1280 / w, box_h * 640 / h)
        aw, ah = w * scale / 1280, h * scale / 640
        ax = fig.add_axes([box_l + (box_w - aw) / 2, box_b + (box_h - ah) / 2, aw, ah])
        ax.imshow(img)
        ax.axis("off")
        fig.savefig(out_path, dpi=100, metadata={"Software": None})
        plt.close(fig)
