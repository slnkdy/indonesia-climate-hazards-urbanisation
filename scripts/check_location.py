"""Compare Urban Centres with rural districts before and after location is accounted for."""

import sys
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazards.classification import CLASSES, classify
from hazards.districts import island_group

MAX_ELEVATION = 500  # m, applied to heat only
HEAT = ["tmax_mean_c", "hot_days_per_year"]
OTHER = ["rx1day_mm", "years_rx1day_above_100mm", "drought_months"]
MODELS = {
    "none": "",
    "island": " + C(island)",
    "island and elevation": " + C(island) + elevation_m",
}


def class_difference(data, name, terms):
    """Urban Centre minus Rural, with a 95% interval clustered by province."""
    data = data.dropna(subset=[name])
    fit = smf.ols(f"{name} ~ C(urban_class, Treatment('Rural')){terms}", data).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(data["province"])[0]}
    )
    term = "C(urban_class, Treatment('Rural'))[T.Urban Centre]"
    low, high = fit.conf_int().loc[term]
    return dict(n=len(data), difference=fit.params[term], ci_low=low, ci_high=high)


def main():
    table = pd.read_csv(ROOT / "data" / "districts.csv")
    table["urban_class"] = classify(table["population_density"], table["nighttime_light"])
    table["island"] = table["province"].map(island_group)
    lowland = table[table["elevation_m"] <= MAX_ELEVATION]

    counts = pd.crosstab(table["island"], table["urban_class"])[CLASSES]
    rows = [
        dict(variable=name, adjusted_for=label,
             **class_difference(lowland if name in HEAT else table, name, terms))
        for name in HEAT + OTHER
        for label, terms in MODELS.items()
    ]
    differences = pd.DataFrame(rows).round(2)

    out = ROOT / "results"
    counts.to_csv(out / "class_counts_by_island.csv")
    differences.to_csv(out / "location_check.csv", index=False)
    print(counts, differences.to_string(index=False), sep="\n\n")


if __name__ == "__main__":
    main()
