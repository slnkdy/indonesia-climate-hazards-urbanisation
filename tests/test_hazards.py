import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazards.classification import classify, matched_light_threshold
from hazards.districts import island_group
from hazards.indices import drought_episodes, hot_days_per_year, rx1day_summary


@pytest.fixture(scope="module")
def table():
    return pd.read_csv(ROOT / "data" / "districts.csv")


def test_class_counts(table):
    counts = classify(table.population_density, table.nighttime_light).value_counts()
    assert counts.to_dict() == {"Rural": 277, "Urban Cluster": 140, "Urban Centre": 94}


def test_light_thresholds(table):
    for pop, light in [(1500, 3.054), (300, 0.288)]:
        found = matched_light_threshold(table.population_density, table.nighttime_light, pop)
        assert found == pytest.approx(light, abs=5e-4)


def test_hot_days_missing_is_not_zero():
    tmax = np.array([[33.0, np.nan], [32.0, np.nan], [34.0, np.nan]])
    result = hot_days_per_year(tmax, n_years=1)
    assert result[0] == 2 and np.isnan(result[1])


def test_rx1day_counts_years():
    mean, years = rx1day_summary(np.array([[50.0, np.nan], [150.0, np.nan]]))
    assert mean[0] == 100 and years[0] == 1
    assert np.isnan(mean[1]) and np.isnan(years[1])


def test_drought_episodes():
    # One 2-month run, one single month that is ignored, one run open at the end.
    spi = np.array([-1.0, -2.0, 0.0, -3.0, 0.0, -1.5, -1.5, -1.5])[:, None]
    duration, magnitude, intensity = drought_episodes(spi)
    assert duration[0] == 5
    assert magnitude[0] == pytest.approx(7.5)
    assert intensity[0] == pytest.approx(1.5)


def test_missing_month_ends_episode():
    spi = np.array([-1.2, np.nan, -1.2, -1.2])[:, None]
    assert drought_episodes(spi)[0][0] == 2


def test_station_table():
    stations = pd.read_csv(ROOT / "data" / "station_check.csv")
    assert (stations["years"] >= 10).all()
    assert (stations["gauge_years_above_100mm"] <= stations["years"]).all()
    assert stations["lat"].between(-11, 6).all() and stations["lon"].between(95, 141).all()


def test_java_has_no_rural_district(table):
    java = table[table.province.map(island_group) == "Java"]
    assert len(java) == 116
    assert "Rural" not in set(classify(table.population_density, table.nighttime_light)[java.index])
