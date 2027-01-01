"""Move gridded values to district level."""

import geopandas as gpd
import numpy as np
import pandas as pd


def grid_mean(districts, lat, lon, **fields):
    """Average 2-D (lat, lon) fields over the grid cells inside each district.

    Returns one row per district, in the order of ``districts``. A district that
    holds no cell centre gets NaN.
    """
    lon2d, lat2d = np.meshgrid(lon, lat)
    cells = gpd.GeoDataFrame(
        {name: np.asarray(values).ravel() for name, values in fields.items()},
        geometry=gpd.points_from_xy(lon2d.ravel(), lat2d.ravel()),
        crs="EPSG:4326",
    ).dropna(subset=list(fields), how="all")
    joined = gpd.sjoin(cells, districts[["geometry"]], predicate="within")
    means = joined.groupby("index_right")[list(fields)].mean()
    return means.reindex(districts.index)


def centroid_series(districts, data, lat="latitude", lon="longitude"):
    """Time series at the grid cell nearest to each district centroid."""
    import xarray as xr

    points = districts.geometry.to_crs("EPSG:4326").centroid
    return data.sel(
        {
            lat: xr.DataArray(points.y.values, dims="district"),
            lon: xr.DataArray(points.x.values, dims="district"),
        },
        method="nearest",
    )


def group_summary(table, value, by="urban_class"):
    """Mean, standard error and sample size of ``value`` per class."""
    out = table.groupby(by)[value].agg(["mean", "sem", "count"])
    out.insert(0, "variable", value)
    return pd.DataFrame(out)


ISLAND_GROUPS = {
    "Sumatra": ["Aceh", "Sumatera", "Riau", "Jambi", "Bengkulu", "Lampung", "Bangka"],
    "Java": ["Jawa", "Jakarta", "Banten", "Yogyakarta"],
    "Bali and Nusa Tenggara": ["Bali", "Nusa Tenggara"],
    "Kalimantan": ["Kalimantan"],
    "Sulawesi": ["Sulawesi", "Gorontalo"],
    "Maluku and Papua": ["Maluku", "Papua"],
}


def island_group(province):
    """Island group of a province name."""
    for island, words in ISLAND_GROUPS.items():
        if any(word in province for word in words):
            return island
    raise ValueError(f"No island group for {province!r}")
