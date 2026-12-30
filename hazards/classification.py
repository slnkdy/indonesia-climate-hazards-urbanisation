"""Three-class urbanisation scheme from population density and night-time light.

Each boundary is a straight line that joins a population density threshold on
the x-axis to a night-time light threshold on the y-axis. A district above the
line belongs to the more urban class, so a very bright district can qualify with
a lower density, and the reverse.
"""

import numpy as np
import pandas as pd

CLASSES = ["Urban Centre", "Urban Cluster", "Rural"]

# Population density thresholds (people per km2), after Eurostat's
# Degree of Urbanisation.
POP_CENTRE = 1500
POP_CLUSTER = 300


def matched_light_threshold(population, light, pop_threshold):
    """Night-time light value at the percentile held by ``pop_threshold``.

    If 10.8% of districts reach the population threshold, this returns the light
    value that the brightest 10.8% of districts reach.
    """
    population = np.asarray(population, dtype=float)
    share_above = np.mean(population >= pop_threshold) * 100
    return float(np.percentile(np.asarray(light, dtype=float), 100 - share_above))


def classify(population, light):
    """Return the urbanisation class of each district as a string Series."""
    population = pd.Series(population, dtype=float)
    light = pd.Series(light, dtype=float)

    def above_line(pop_threshold):
        light_threshold = matched_light_threshold(population, light, pop_threshold)
        return light >= light_threshold * (1 - population / pop_threshold)

    labels = np.select(
        [above_line(POP_CENTRE), above_line(POP_CLUSTER)],
        ["Urban Centre", "Urban Cluster"],
        default="Rural",
    )
    return pd.Series(labels, index=population.index, name="urban_class")
