"""Compare CHIRPS rainfall with rain gauges at weather stations of BMKG."""

from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID, BLUE = "#1f1f1d", "#5f5e58", "#e4e3dd", "#2a78d6"
PLAIN = ccrs.PlateCarree()
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.axisbelow": True})


def summarise(table):
    """Agreement of the two sources over all stations, for the wettest day and the annual total."""
    rows = {}
    for name in ("rx1day", "annual"):
        gauge, satellite = table[f"gauge_{name}_mm"], table[f"chirps_{name}_mm"]
        rows[name] = {"gauge_mean_mm": gauge.mean(), "chirps_mean_mm": satellite.mean(),
                      "median_ratio": (satellite / gauge).median(),
                      "pearson_r": gauge.corr(satellite), "spearman_rho": gauge.corr(satellite, method="spearman")}
    return pd.DataFrame(rows).T.rename_axis("quantity")


def scatter(ax, table, name, title, step):
    gauge, satellite = table[f"gauge_{name}_mm"], table[f"chirps_{name}_mm"]
    top = max(gauge.max(), satellite.max()) * 1.05
    ax.plot([0, top], [0, top], color=MUTED, linewidth=1, linestyle="--")
    ax.scatter(gauge, satellite, s=45, color=BLUE, edgecolor="white", linewidth=0.8)
    ax.set(xlim=(0, top), ylim=(0, top), aspect="equal", xlabel="Rain gauge (mm)", ylabel="CHIRPS (mm)")
    ax.set_xticks(np.arange(0, top, step))
    ax.set_yticks(np.arange(0, top, step))
    ax.grid(color=GRID)
    ax.set_title(title, loc="left", fontweight="bold")


def figure(table):
    fig = plt.figure(figsize=(12, 9.4), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=(1, 1.05))
    ax = fig.add_subplot(grid[0, :], projection=PLAIN)
    ax.set_extent([94.5, 141.6, -11.4, 6.6], PLAIN)
    ax.add_feature(cfeature.LAND.with_scale("10m"), facecolor="#e9e8e3")
    ax.add_feature(cfeature.COASTLINE.with_scale("10m"), edgecolor="#8d8c85", linewidth=0.5)
    ax.add_feature(cfeature.BORDERS.with_scale("10m"), edgecolor=INK, linewidth=0.8, linestyle="--")
    share = 100 * table["chirps_rx1day_mm"] / table["gauge_rx1day_mm"]
    shown = ax.scatter(table["lon"], table["lat"], c=share, cmap="YlGnBu", vmin=30, vmax=100, s=85, edgecolor=INK,
                       linewidth=0.8, transform=PLAIN, zorder=3)
    ax.spines["geo"].set_edgecolor(GRID)
    ax.set_title("Mean Rx1day in CHIRPS as a share of the rain gauge", loc="left", fontweight="bold")
    fig.colorbar(shown, ax=ax, shrink=0.75, pad=0.01, label="%")
    scatter(fig.add_subplot(grid[1, 0]), table, "annual", "Annual rainfall", 1000)
    scatter(fig.add_subplot(grid[1, 1]), table, "rx1day", "Wettest day of the year (Rx1day)", 50)
    fig.savefig(ROOT / "figures" / "station_check.png", dpi=150)


def main():
    table = pd.read_csv(ROOT / "data" / "station_check.csv")
    summary = summarise(table).round(2)
    summary.to_csv(ROOT / "results" / "station_check.csv")
    print(summary.to_string())
    for source in ("gauge", "chirps"):
        print(source, "years above 100 mm:", round(table[f"{source}_years_above_100mm"].sum() / table["years"].sum(), 3))
    figure(table)


if __name__ == "__main__":
    main()
