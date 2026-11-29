"""
Builds the three project figures that have no screenshot in the repository,
using the project's own data and outputs:

  ltv-figure.png            median predicted LTV by tier
                            (from Life time value_tiers.csv)
  churn-figure.png          share of clients flagged high risk
                            (from churn_action_list.csv)
  segmentation-figure.png   PCA projection of a k=4 K-means run
                            (from Bank_Churn.csv, same method as the notebook)

Outputs go to tools/source/ and are framed by tools/make_covers.py.

Run:  python tools/make_figures.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "source"
DATA = Path(r"C:\Users\Sajib\AppData\Local\Temp\opencode\covers-src")

INK = "#0b1714"
MUTED = "#5f7269"
ACCENT = "#059669"
GRID = "#e3ebe7"
TINT = "#d7efe5"

plt.rcParams.update({
    "font.family": "Segoe UI",
    "text.color": INK,
    "axes.labelcolor": MUTED,
    "axes.edgecolor": "#c9d8d1",
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


def new_figure():
    fig = plt.figure(figsize=(10, 5), dpi=200)
    return fig


def save(fig, name):
    path = OUT / name
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"{name}: {path.stat().st_size // 1024} KB")


def ltv():
    df = pd.read_csv(DATA / "ltv-tiers.csv")
    order = ["Platinum", "Gold", "Silver", "Bronze"]
    med = df.groupby("tier")["ltv_forecast"].median().reindex(order)
    counts = df["tier"].value_counts().reindex(order)

    fig = new_figure()
    ax = fig.add_axes([0.13, 0.16, 0.80, 0.72])
    colors = [ACCENT, "#3fae87", "#7cc9ac", "#b7dfd0"]
    bars = ax.barh(order, med.values, color=colors, height=0.62, zorder=3)
    ax.invert_yaxis()
    ax.set_xlim(0, 50000)
    ax.grid(axis="x", color=GRID, linewidth=1, zorder=0)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}K"))
    ax.tick_params(axis="both", length=0, labelsize=20)
    ax.set_xlabel("median predicted lifetime value (per client)", fontsize=17, labelpad=12)

    for bar, value in zip(bars, med.values):
        label = f"{value/1000:.1f}K" if value >= 1000 else f"{value:.0f}"
        ax.text(
            bar.get_width() + 700, bar.get_y() + bar.get_height() / 2,
            label, va="center", ha="left", fontsize=20, color=INK, fontweight="semibold",
        )

    ax.text(0.99, 1.06, f"n = {len(df):,} clients", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=15, color=MUTED)
    save(fig, "ltv-figure.png")


def churn():
    df = pd.read_csv(DATA / "churn-action.csv")
    high = int((df["risk_band"] == "High").sum())
    low = int((df["risk_band"] == "Low").sum())
    total = high + low
    share = high / total

    fig = new_figure()
    ax = fig.add_axes([0.275, 0.06, 0.45, 0.88])
    ax.set_aspect("equal")
    ax.pie(
        [high, low],
        colors=[ACCENT, "#cfe3da"],
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.26, edgecolor="white", linewidth=3),
    )
    ax.text(0, 0.12, f"{share*100:.0f}%", ha="center", va="center",
            fontsize=72, fontweight="bold", color=INK)
    ax.text(0, -0.20, "high risk", ha="center", va="center", fontsize=20, color=MUTED)
    ax.text(0, -0.40, f"{high:,} of {total:,} clients", ha="center", va="center",
            fontsize=14, color=MUTED)
    save(fig, "churn-figure.png")


def segmentation():
    from matplotlib.colors import LinearSegmentedColormap

    df = pd.read_csv(DATA / "bank.csv")
    features = ["Age", "Balance", "CreditScore", "Tenure", "NumOfProducts", "EstimatedSalary"]
    labels_feat = ["Age", "Balance", "Credit score", "Tenure", "Products", "Salary"]
    X = StandardScaler().fit_transform(df[features].fillna(0))

    k = 4
    labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)
    profile = pd.DataFrame(X, columns=features).groupby(labels).mean()

    cmap = LinearSegmentedColormap.from_list(
        "profile", ["#b45309", "#f3f6f4", "#059669"]
    )

    fig = new_figure()
    ax = fig.add_axes([0.255, 0.14, 0.715, 0.72])
    im = ax.imshow(profile.values, cmap=cmap, vmin=-1.1, vmax=1.1, aspect="auto")

    ax.set_xticks(range(len(features)))
    ax.set_xticklabels(labels_feat, fontsize=15)
    ax.set_yticks(range(k))
    ax.set_yticklabels([f"Cluster {i + 1} · {int((labels == i).sum()):,}"
                        for i in range(k)], fontsize=14)
    ax.tick_params(length=0, pad=8)
    for spine in ax.spines.values():
        spine.set_visible(False)

    # white cell separators
    ax.set_xticks([x - 0.5 for x in range(1, len(features))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, k)], minor=True)
    ax.grid(which="minor", color="white", linewidth=4)
    ax.tick_params(which="minor", length=0)

    for r in range(k):
        for c in range(len(features)):
            value = profile.values[r, c]
            ax.text(c, r, f"{value:+.1f}", ha="center", va="center", fontsize=14,
                    color="white" if abs(value) > 0.62 else INK)

    ax.text(1.0, 1.06, "mean z-score per cluster  ·  k = 4", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=14, color=MUTED)
    save(fig, "segmentation-figure.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ltv()
    churn()
    segmentation()
