"""Draw the README figures. The maps need the GAUL polygons."""

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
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
MAPS = [
    ("hot_days_per_year", "Hot days per year",
     "Days with a maximum temperature above 32.98 °C. Grey: above 500 m, or no data",
     ["#fff0d9", "#fdbb6b", "#ec6a2a", "#a82a12", "#4f0d0a"]),
    ("rx1day_mm", "Heaviest day of rain each year (mm)",
     "Mean Rx1day. Grey: no data",
     ["#eaf3fc", "#9cc6ef", "#3987e5", "#1a559e", "#08244a"]),
    ("drought_months", "Months in drought",
     "Total months in SPI-3 drought episodes, 1987 to 2016. Grey: no data",
     ["#fbf3e0", "#e6c88a", "#bd8a3c", "#7d5118", "#3a2208"]),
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


def load_shapes(table, polygons):
    import geopandas as gpd

    shapes = gpd.read_file(polygons)
    shapes["geometry"] = shapes.geometry.simplify(0.01)
    return shapes.merge(table, left_on=["gaul1_name", "gaul2_name"],
                        right_on=["province", "district"], validate="one_to_one")


def class_map(shapes):
    fig, ax = plt.subplots(figsize=(12, 5))
    shapes.plot(ax=ax, color=shapes["urban_class"].map(COLOURS), edgecolor="white", linewidth=0.2)
    counts = shapes["urban_class"].value_counts()
    ax.legend(handles=[Patch(color=COLOURS[c], label=f"{c} ({counts[c]})") for c in CLASSES],
              loc="lower left", frameon=False)
    ax.set_title("Urbanisation class of 511 Indonesian districts", loc="left", fontweight="bold")
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "urban_class_map.png", dpi=160)


def hazard_maps(shapes):
    """One map per hazard. Colours span the 2nd to 98th percentile."""
    fig = plt.figure(figsize=(12, 15.6))
    for i, (column, title, note, colours) in enumerate(MAPS):
        values = shapes[column]
        if column == "hot_days_per_year":
            values = values.where(shapes["elevation_m"] <= 500)
        cmap = LinearSegmentedColormap.from_list(column, colours)
        norm = Normalize(*values.quantile([0.02, 0.98]))
        base = 1 - (i + 1) / 3
        ax = fig.add_axes([0.02, base + 0.005, 0.96, 0.275])
        shapes.assign(value=values).plot(
            ax=ax, column="value", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.15,
            missing_kwds={"color": "#d5d5d2"},
        )
        ax.set_axis_off()
        fig.text(0.03, base + 0.315, title, fontsize=17, fontweight="bold", va="top")
        fig.text(0.03, base + 0.297, note, fontsize=10.5, color=MUTED, va="top")
        key = fig.add_axes([0.72, base + 0.3, 0.24, 0.009])
        bar = fig.colorbar(ScalarMappable(norm, cmap), cax=key, orientation="horizontal", extend="both")
        bar.outline.set_visible(False)
        key.tick_params(length=0, labelsize=10)
    fig.savefig(ROOT / "figures" / "hazard_maps.png", dpi=130)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--districts", help="GAUL level 2 polygons, for the maps")
    args = parser.parse_args()
    table = pd.read_csv(ROOT / "data" / "districts.csv")
    table["urban_class"] = classify(table["population_density"], table["nighttime_light"])
    (ROOT / "figures").mkdir(exist_ok=True)
    hazard_figure(table)
    if args.districts:
        shapes = load_shapes(table, args.districts)
        class_map(shapes)
        hazard_maps(shapes)


if __name__ == "__main__":
    main()
