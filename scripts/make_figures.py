"""Draw the README figures. The map needs the GAUL polygons."""

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazards.classification import CLASSES, classify

COLOURS = {"Urban Centre": "#104281", "Urban Cluster": "#3987e5", "Rural": "#86b6ef"}
INK, MUTED, GRID = "#1f1f1d", "#5f5e58", "#e4e3dd"
PANELS = [
    ("hot_days_per_year", "Hot days per year", "districts up to 500 m"),
    ("rx1day_mm", "Mean Rx1day (mm)", "all elevations"),
    ("drought_months", "Months in drought, 1987 to 2016", "all elevations"),
]

plt.rcParams.update(
    {"font.size": 10, "text.color": INK, "axes.labelcolor": INK,
     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID}
)


def hazard_figure(table):
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    order = CLASSES[::-1]
    for ax, (column, title, scope) in zip(axes, PANELS):
        data = table[table["elevation_m"] <= 500] if column == "hot_days_per_year" else table
        groups = [data.loc[data["urban_class"] == c, column].dropna() for c in order]
        boxes = ax.boxplot(
            groups, orientation="horizontal", widths=0.5, patch_artist=True, showfliers=False,
            medianprops={"color": "white", "linewidth": 2},
            whiskerprops={"color": MUTED}, capprops={"color": MUTED},
        )
        for patch, name in zip(boxes["boxes"], order):
            patch.set(facecolor=COLOURS[name], edgecolor="none")
        for y, values in enumerate(groups, start=1):
            ax.plot(values.mean(), y, "D", color="white", markeredgecolor=INK, markersize=6)
            ax.annotate(f"mean {values.mean():.1f}", (values.mean(), y), (0, 17),
                        textcoords="offset points", ha="center", fontsize=9)
        ax.set_yticks(range(1, 4), order)
        ax.set_ylim(0.5, 3.75)
        ax.set_title(f"{title}\n", loc="left", fontsize=11, fontweight="bold")
        ax.text(0, 1.03, scope, transform=ax.transAxes, color=MUTED, fontsize=9)
        ax.grid(axis="x", color=GRID)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "hazards_by_class.png", dpi=160)


def class_map(table, polygons):
    import geopandas as gpd

    shapes = gpd.read_file(polygons)
    shapes["geometry"] = shapes.geometry.simplify(0.01)
    shapes = shapes.merge(table, left_on=["gaul1_name", "gaul2_name"],
                          right_on=["province", "district"], validate="one_to_one")
    fig, ax = plt.subplots(figsize=(12, 5))
    shapes.plot(ax=ax, color=shapes["urban_class"].map(COLOURS), edgecolor="white", linewidth=0.2)
    counts = table["urban_class"].value_counts()
    ax.legend(handles=[Patch(color=COLOURS[c], label=f"{c} ({counts[c]})") for c in CLASSES],
              loc="lower left", frameon=False)
    ax.set_title("Urbanisation class of 511 Indonesian districts", loc="left", fontweight="bold")
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "urban_class_map.png", dpi=160)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--districts", help="GAUL level 2 polygons, for the map")
    args = parser.parse_args()
    table = pd.read_csv(ROOT / "data" / "districts.csv")
    table["urban_class"] = classify(table["population_density"], table["nighttime_light"])
    (ROOT / "figures").mkdir(exist_ok=True)
    hazard_figure(table)
    if args.districts:
        class_map(table, args.districts)


if __name__ == "__main__":
    main()
