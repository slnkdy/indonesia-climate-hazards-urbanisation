"""Draw the README figures. The maps need the GAUL polygons."""

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazards.classification import CLASSES, classify

COLOURS = {"Urban Centre": "#104281", "Urban Cluster": "#3987e5", "Rural": "#86b6ef"}
INK, MUTED, GRID = "#1f1f1d", "#5f5e58", "#e4e3dd"
INDONESIA = (94.5, 141.6, -11.4, 6.6)
JAVA = (104.9, 115.8, -8.95, -5.7)
CITIES = {  # longitude, latitude, label above (1) or below (-1)
    "Jakarta": (106.83, -6.18, 1), "Bandung": (107.61, -6.92, -1),
    "Semarang": (110.42, -6.99, 1), "Yogyakarta": (110.37, -7.80, -1),
    "Surabaya": (112.75, -7.26, 1), "Denpasar": (115.22, -8.66, 1),
}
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
    # Simplifies shared borders once, so no gaps open between neighbours.
    shapes["geometry"] = shapes.geometry.simplify_coverage(0.003)
    shapes = shapes.merge(table, left_on=["gaul1_name", "gaul2_name"],
                          right_on=["province", "district"], validate="one_to_one")
    if len(shapes) != len(table):
        raise SystemExit(f"Only {len(shapes)} of {len(table)} districts match the polygons by name.")
    return shapes


def neighbours():
    """Countries around Indonesia, from Natural Earth."""
    import geopandas as gpd
    from cartopy.io import shapereader

    land = gpd.read_file(shapereader.natural_earth("10m", "cultural", "admin_0_countries"))
    return land[land["ADM0_A3"] != "IDN"].cx[90:145, -15:10]


def base_map(ax, shapes, around, extent):
    """Frame, neighbouring countries and province outlines."""
    around.plot(ax=ax, color="#e3e2dc", edgecolor="#8d8c85", linewidth=0.6, zorder=1)
    shapes.dissolve("province").boundary.plot(ax=ax, color=INK, linewidth=0.45, zorder=4)
    ax.set(xlim=extent[:2], ylim=extent[2:], xticks=[], yticks=[], xlabel="", ylabel="", facecolor="#f4f8fb")
    ax.set_aspect("equal")
    ax.spines[:].set(visible=True, color=GRID)


def class_map(shapes, around):
    fig, ax = plt.subplots(figsize=(12, 5.2), layout="constrained")
    shapes.plot(ax=ax, color=shapes["urban_class"].map(COLOURS), edgecolor="white",
                linewidth=0.15, zorder=3)
    base_map(ax, shapes, around, INDONESIA)
    counts = shapes["urban_class"].value_counts()
    ax.legend(handles=[Patch(color=COLOURS[c], label=f"{c} ({counts[c]})") for c in CLASSES],
              loc="lower left", frameon=False)
    ax.set_title("Urbanisation class of 511 Indonesian districts", loc="left", fontweight="bold")
    fig.savefig(ROOT / "figures" / "urban_class_map.png", dpi=180)


def hazard_maps(shapes, around, extent, name, height, cities=()):
    """One map per hazard. Colours span the 2nd to 98th percentile of all districts."""
    fig, axes = plt.subplots(3, 1, figsize=(12, height), layout="constrained")
    fig.get_layout_engine().set(hspace=0.04)
    for ax, (column, title, note, colours) in zip(axes, MAPS):
        values = shapes[column]
        if column == "hot_days_per_year":
            values = values.where(shapes["elevation_m"] <= 500)
        cmap = LinearSegmentedColormap.from_list(column, colours)
        norm = Normalize(*values.quantile([0.02, 0.98]))
        shapes.assign(value=values).plot(
            ax=ax, column="value", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.15,
            missing_kwds={"color": "#bdbcb6"}, zorder=3,
        )
        base_map(ax, shapes, around, extent)
        for city, (lon, lat, side) in cities:
            ax.plot(lon, lat, "o", color="white", markeredgecolor=INK, markersize=5, zorder=5)
            ax.annotate(city, (lon, lat), (0, 9 * side), textcoords="offset points", ha="center",
                        va="center", fontsize=10, zorder=6,
                        path_effects=[withStroke(linewidth=2.5, foreground="white")])
        ax.set_title(f"{title}\n", loc="left", fontsize=15, fontweight="bold")
        ax.text(0, 1.015, note, transform=ax.transAxes, fontsize=10, color=MUTED, va="bottom")
        bar = fig.colorbar(ScalarMappable(norm, cmap), ax=ax, extend="both", shrink=0.8,
                           pad=0.01, aspect=22)
        bar.outline.set_visible(False)
        bar.ax.tick_params(length=0, labelsize=10)
    fig.savefig(ROOT / "figures" / name, dpi=150)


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
        around = neighbours()
        class_map(shapes, around)
        hazard_maps(shapes, around, INDONESIA, "hazard_maps.png", 15)
        hazard_maps(shapes, around, JAVA, "hazard_maps_java.png", 12.6, CITIES.items())


if __name__ == "__main__":
    main()
