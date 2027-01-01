<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/banner-dark.png">
  <img src="figures/banner-light.png" alt="Climate hazards along Indonesia's urban to rural gradient. BSc thesis, Institut Teknologi Bandung, 2025.">
</picture>

This repository classifies 511 Indonesian districts by their degree of urbanisation and compares extreme heat, extreme rainfall and drought between the classes for 1987 to 2016.

It is a cleaned and tested version of the code behind my undergraduate thesis in Meteorology at Institut Teknologi Bandung (2025).

![Urbanisation class of 511 Indonesian districts](figures/urban_class_map.png)

## Main results

| Class | Districts | Mean daily Tmax (°C) | Hot days per year | Mean Rx1day (mm) | Months in drought, 1987 to 2016 |
|---|---|---|---|---|---|
| Urban Centre | 94 | 31.76 ± 0.11 | 76.6 ± 6.8 | 61.4 ± 2.2 | 43.6 ± 0.7 |
| Urban Cluster | 140 | 31.00 ± 0.14 | 46.8 ± 5.4 | 65.0 ± 1.5 | 43.2 ± 0.7 |
| Rural | 277 | 30.93 ± 0.11 | 55.7 ± 4.8 | 66.7 ± 1.2 | 47.9 ± 0.4 |

*Values are class means ± standard error. Tmax is the daily maximum temperature and Rx1day the annual maximum of daily rainfall. Heat uses only districts with a mean elevation up to 500 m, so that cool highland areas do not hide the urban signal. Sample sizes are in [`results/class_summary.csv`](results/class_summary.csv).*

Urban Centres have the most hot days, about 21 more per year than rural districts. Rural districts spend the most months in drought and have the highest mean Rx1day. Correlations with population density and night-time light are weak, with absolute values up to 0.21 (Pearson) and 0.30 (Spearman), so urbanisation alone explains little of the variation between districts.

### Where each hazard is strongest

![Maps of hot days, heaviest daily rainfall and months in drought in 511 districts](figures/hazard_maps.png)

The three hazards have different geographies. Hot days peak in the eastern lowlands of Sumatra, the heaviest rain days fall mostly in the eastern part of the country, and drought is longest in northern Sulawesi and North Maluku. Java has the densest cluster of Urban Centres, yet its average district is below the national average for all three. This is consistent with the weak correlations above.

At the national scale the districts of Java are hard to see, so the same three hazards are shown again for Java and Bali.

![The same three hazards in the districts of Java and Bali](figures/hazard_maps_java.png)

*Both figures use one colour scale, set by all 511 districts. Black lines are provinces.*

In Java, Sidoarjo (135) and Jakarta (129) have the most hot days per year. The highest mean Rx1day is in West Java, led by Bogor city (105 mm). Months in drought fall from west to east, with a district average of 50 in Banten and 36 in East Java.

### Comparison between classes

![Hazards by urbanisation class](figures/hazards_by_class.png)

*Boxes show the interquartile range of the districts, the white line is the median and the diamond is the mean. Points beyond the whiskers are not drawn.*

### Effect of location

Urban Centres are mostly lowland districts, and 54 of the 94 are in Java, where no district is classed as rural. The difference between classes may therefore reflect where the districts are. The table gives the Urban Centre mean minus the Rural mean before and after a linear regression accounts for location.

| Hazard | Not adjusted | Adjusted for island group and elevation |
|---|---|---|
| Mean daily Tmax (°C) | 0.83 (0.41 to 1.25) | 0.05 (-0.26 to 0.36) |
| Hot days per year | 20.9 (1.0 to 40.7) | -3.8 (-19.0 to 11.5) |
| Mean Rx1day (mm) | -5.3 (-11.4 to 0.7) | 1.0 (-5.2 to 7.2) |
| Months in drought | -4.4 (-8.2 to -0.5) | -0.7 (-2.5 to 1.2) |

*Brackets show 95% confidence intervals with standard errors clustered by province. All models are in [`results/location_check.csv`](results/location_check.csv).*

Once location is included, no clear difference remains for any of the four hazards. The class means above describe where hazards occur and do not show an effect of urbanisation. The intervals are wide, so a moderate effect cannot be ruled out.

## Check against rain gauges

![CHIRPS compared with rain gauges at 46 weather stations](figures/station_check.png)

*Means over the years 1987 to 2014 that have at least 330 days of data, for stations with at least ten such years. Dashed line: equal values.*

The thesis used satellite rainfall only. In 2026 I compared it with rain gauges at 46 weather stations. Annual totals agree well (correlation 0.92, median ratio 1.05), but the wettest days do not. Mean Rx1day in CHIRPS is typically 56% of the gauge value, with a correlation of 0.66 between stations. The gauges recorded more than 100 mm in a day in 64% of the station years, and CHIRPS did so in 17%.

Part of the difference is expected, because a CHIRPS cell is an average over about 30 km² and a gauge measures one point. The Rx1day values in this project can therefore be used to compare districts, with some caution, but they should not be read as the rainfall that a gauge or a drainage system would receive. The count of years above 100 mm is far too low for the same reason. The ratio also differs by place: it is below 50% at most stations on the north coast of Java and above 80% at three in Maluku, so part of the contrast between west and east on the map comes from the data set.

## Method

### Urbanisation class

Population density thresholds of 1,500 and 300 people per km² are taken from the Degree of Urbanisation. The official method applies them to connected 1 km² cells with a minimum population, while this project applies them to district means, so the classes are an approximation of the official ones. Each one is paired with the night-time light value at the same percentile (3.054 and 0.288 nW/cm²/sr). A straight line joins each pair, and districts above the line belong to the more urban class.

### Hazard indices

| Hazard | Index | District value |
|---|---|---|
| Heat | Mean daily Tmax; days per year above 32.98 °C | Grid cell nearest to the district centroid |
| Rainfall | Mean annual maximum daily rainfall (Rx1day); number of years with Rx1day above 100 mm | Mean of the grid cells inside the district |
| Drought | Months in episodes with SPI-3 at or below -1.0 for two months or longer | Mean of the grid cells inside the district |

SPI-3 is the Standardised Precipitation Index over three months. The heat threshold of 32.98 °C is the 90th percentile of daily Tmax in districts up to 500 m, taken from CHIRTS averaged to a 1° grid. At the full 0.05° resolution the 90th percentile over all land cells is 33.22 °C.

## Run it

```bash
pip install -r requirements.txt
python scripts/run_analysis.py   # writes the tables in results/
python scripts/make_figures.py   # writes the box plots
python scripts/check_location.py # adjusts for island group and elevation
python scripts/check_stations.py # compares CHIRPS with rain gauges
pytest
```

To draw the maps, add `--districts path/to/gaul_level2.shp`. To rebuild the hazard values from the gridded data, see `python scripts/build_district_table.py --help`.

```
hazards/    classification, hazard indices and district averages
scripts/    analysis, figures and the rebuild from gridded data
data/       one row per district, and one per rain gauge
results/    output tables
tests/      unit tests and a check of the class counts
gee/        CHIRPS values at the stations, for Google Earth Engine
```

## Data

The gridded files and boundaries are too large to include. `data/districts.csv` holds the values derived from them.

| Data | Source | Terms |
|---|---|---|
| Daily maximum temperature | CHIRTS-daily, [Verdin et al. (2020)](https://doi.org/10.1038/s41597-020-00643-7) | Public domain |
| Rainfall and SPI-3 | CHIRPS, [Funk et al. (2015)](https://doi.org/10.1038/sdata.2015.66) | Public domain |
| Rain gauges | [Southeast Asian Climate Assessment & Dataset](https://doi.org/10.1175/BAMS-D-13-00249.1) (SACA&D), Van den Besselaar et al. (2015); stations of BMKG. Only means per station are included | Free for research and education with citation |
| Station coordinates | [Integrated Surface Database](https://registry.opendata.aws/noaa-isd/), NOAA | Public domain |
| Population density, 2015 | GPWv4 Revision 11, [CIESIN (2018)](https://doi.org/10.7927/H49C6VHW) | CC BY 4.0 |
| Night-time light, 2016 | VIIRS annual composite V1, Earth Observation Group; Elvidge et al. (2017), *International Journal of Remote Sensing* 38(21), 5860-5879 | Many EOG products are CC BY 4.0; see the [provider page](https://eogdata.mines.edu/products/vnl) |
| Elevation | SRTM | Public domain |
| District boundaries | GAUL 2024, [FAO](https://doi.org/10.4060/cd4262en) | CC BY 4.0 |
| Neighbouring countries on the maps | [Natural Earth](https://www.naturalearthdata.com/), 1:10 million | Public domain |

The five cities of Jakarta are merged into one district. Boundaries are shown for analysis only and express no opinion on the legal status of any territory.

## Limitations

- Heat is sampled at one point per district, while rainfall and drought are averaged over the district. The two are not fully comparable for large districts.
- Four small districts (Kota Sibolga, Kepulauan Seribu, Kota Pasuruan and Kota Bukittinggi) contain no rainfall grid centre and have no rainfall or drought value.
- Seventeen coastal and island districts have no temperature value. The thesis counted them as zero hot days. Here they are treated as missing, which raises the Urban Cluster mean from 44.7 to 46.8 and the Rural mean from 52.7 to 55.7. The Urban Centre mean stays at 76.6 and the order of the classes does not change.
- Rainfall values were rebuilt from the gridded Rx1day data with this code. Temperature and drought values come from the original full-resolution thesis run. This code was tested for them on coarser grids only.
- CHIRPS already uses some rain gauges, so the check is not fully independent. Many station records have gaps, and two pairs of neighbouring stations share a few years of data.
- District standard errors ignore spatial correlation between neighbours, so differences between classes look more certain than they are.

## Author and acknowledgements

Shulhan Al Khalidy. The thesis was supervised by Dr. Muhammad Rais Abdillah and Muhammad Ridho Syahputra.

The code is released under the [MIT Licence](LICENSE). The data keep the terms of their sources.
