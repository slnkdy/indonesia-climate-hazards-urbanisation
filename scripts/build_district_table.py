"""Rebuild the hazard columns of the district table from the raw gridded data.

Only needed to start from the original datasets. The table that the analysis
uses is already in data/districts.csv.

Example:
    python scripts/build_district_table.py --districts adm.shp \
        --tmax Tmax.nc --rx1day rx1day.nc --spi3 spi3.nc --out rebuilt.csv
"""

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hazards.classification import classify
from hazards.districts import centroid_series, grid_mean
from hazards.indices import drought_episodes, hot_days_per_year, rx1day_summary

PERIOD = slice("1987-01-01", "2016-12-31")
N_YEARS = 30


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--districts", required=True, help="GAUL level 2 polygons")
    parser.add_argument("--tmax", help="daily Tmax, NetCDF variable Tmax")
    parser.add_argument("--rx1day", help="annual Rx1day, NetCDF variable rx1day")
    parser.add_argument("--spi3", help="monthly SPI-3, NetCDF variable spi3")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    districts = gpd.read_file(args.districts)
    table = pd.DataFrame(
        {
            "province": districts["gaul1_name"],
            "district": districts["gaul2_name"],
            # Kota Baru in South Kalimantan is a regency, in spite of its name.
            "status": np.where(districts["gaul2_name"].str.startswith("Kota ")
                               & (districts["gaul2_name"] != "Kota Baru"), "Kota", "Kabupaten"),
            "elevation_m": districts["Elev_Mean"],
            "population_density": districts["Pop_Mean"],
            "nighttime_light": districts["VNL_Mean"],
            "urban_class": classify(districts["Pop_Mean"], districts["VNL_Mean"]),
        }
    )

    if args.tmax:
        tmax = xr.open_dataset(args.tmax)["Tmax"].sel(time=PERIOD)
        lat = "latitude" if "latitude" in tmax.dims else "lat"
        lon = "longitude" if "longitude" in tmax.dims else "lon"
        series = centroid_series(districts, tmax, lat, lon).transpose("time", ...)
        table["tmax_mean_c"] = series.mean("time").values
        table["hot_days_per_year"] = hot_days_per_year(series.values, N_YEARS)

    if args.rx1day:
        rx = xr.open_dataset(args.rx1day)["rx1day"]
        rx = rx.sel(year=slice(1987, 2016)).transpose("year", "latitude", "longitude")
        mean, years = rx1day_summary(rx.values)
        table = table.join(
            grid_mean(
                districts, rx.latitude, rx.longitude,
                rx1day_mm=mean, years_rx1day_above_100mm=years,
            )
        )

    if args.spi3:
        spi = xr.open_dataset(args.spi3)["spi3"].sel(time=PERIOD)
        spi = spi.transpose("time", "latitude", "longitude")
        duration, magnitude, intensity = drought_episodes(spi.values)
        table = table.join(
            grid_mean(
                districts, spi.latitude, spi.longitude,
                drought_months=duration, drought_magnitude=magnitude,
                drought_intensity=intensity,
            )
        )

    table.to_csv(args.out, index=False)
    print(f"Wrote {len(table)} districts to {args.out}")


if __name__ == "__main__":
    main()
