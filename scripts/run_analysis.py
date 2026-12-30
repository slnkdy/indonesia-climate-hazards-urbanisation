"""Compare hazards between urbanisation classes and test correlations."""

import sys
from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hazards.classification import CLASSES, classify
from hazards.districts import group_summary

MAX_ELEVATION = 500  # m, applied to heat only
HEAT = ["tmax_mean_c", "hot_days_per_year"]
OTHER = ["rx1day_mm", "years_rx1day_above_100mm", "drought_months"]


def main():
    table = pd.read_csv(ROOT / "data" / "districts.csv")
    table["urban_class"] = classify(
        table["population_density"], table["nighttime_light"]
    )
    lowland = table[table["elevation_m"] <= MAX_ELEVATION]

    classes = (
        pd.crosstab(table["urban_class"], table["status"], margins=True, margins_name="Total")
        .reindex([*CLASSES, "Total"])
    )
    summary = pd.concat(
        group_summary(lowland if name in HEAT else table, name).reindex(CLASSES)
        for name in HEAT + OTHER
    )

    rows = []
    for name in HEAT + OTHER:
        data = lowland if name in HEAT else table
        for indicator in ["population_density", "nighttime_light"]:
            pair = data[[indicator, name]].dropna()
            r, p = stats.pearsonr(pair[indicator], pair[name])
            rho, p_rho = stats.spearmanr(pair[indicator], pair[name])
            rows.append(
                dict(variable=name, indicator=indicator, n=len(pair),
                     pearson_r=r, pearson_p=p, spearman_rho=rho, spearman_p=p_rho)
            )
    correlations = pd.DataFrame(rows)

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    classes.to_csv(out / "class_counts.csv")
    summary.round(3).to_csv(out / "class_summary.csv")
    correlations.round(4).to_csv(out / "correlations.csv", index=False)
    for title, frame in [("Classes", classes), ("Hazards by class", summary.round(2)),
                         ("Correlations", correlations.round(3))]:
        print(f"\n{title}\n{frame.to_string()}")


if __name__ == "__main__":
    main()
