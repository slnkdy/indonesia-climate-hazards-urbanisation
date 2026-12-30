"""Climate hazard indices computed along the time axis (axis 0)."""

import numpy as np

HOT_DAY_THRESHOLD = 32.98  # degC, 90th percentile of daily Tmax in the study
HEAVY_RAIN_THRESHOLD = 100.0  # mm per day
DROUGHT_THRESHOLD = -1.0  # SPI-3
MIN_DROUGHT_MONTHS = 2


def hot_days_per_year(tmax, n_years, threshold=HOT_DAY_THRESHOLD):
    """Mean number of days per year with Tmax above ``threshold``.

    Series without any valid value return NaN. A plain ``(tmax > t).sum()`` would
    report them as zero hot days.
    """
    tmax = np.asarray(tmax, dtype=float)
    count = (tmax > threshold).sum(axis=0) / n_years
    return np.where(np.isfinite(tmax).any(axis=0), count, np.nan)


def rx1day_summary(rx1day, threshold=HEAVY_RAIN_THRESHOLD):
    """Mean annual maximum daily rainfall and the number of years above ``threshold``.

    ``rx1day`` holds one value per year, so the second result counts years, not
    rainfall events.
    """
    rx1day = np.asarray(rx1day, dtype=float)
    valid = np.isfinite(rx1day)
    n = valid.sum(axis=0)
    total = np.where(valid, rx1day, 0).sum(axis=0)
    mean = np.divide(total, n, out=np.full(n.shape, np.nan), where=n > 0)
    years = np.where(n > 0, (rx1day > threshold).sum(axis=0), np.nan)
    return mean, years


def drought_episodes(spi, threshold=DROUGHT_THRESHOLD, min_months=MIN_DROUGHT_MONTHS):
    """Total duration, total magnitude and mean intensity of drought episodes.

    An episode is a run of at least ``min_months`` consecutive months with
    SPI <= ``threshold``. Duration is in months, magnitude is the sum of |SPI|,
    and intensity is the mean over episodes of magnitude divided by duration.
    A missing month ends the current episode.
    """
    spi = np.asarray(spi, dtype=float)
    shape = spi.shape[1:]
    duration, magnitude, intensity_sum, episodes = (np.zeros(shape) for _ in range(4))
    run_length, run_magnitude = np.zeros(shape), np.zeros(shape)

    # The extra month of +inf closes episodes that are still open at the end.
    for month in np.concatenate([spi, np.full((1, *shape), np.inf)]):
        dry = month <= threshold
        closing = ~dry & (run_length >= min_months)
        duration += np.where(closing, run_length, 0)
        magnitude += np.where(closing, run_magnitude, 0)
        intensity_sum += np.where(closing, run_magnitude / np.maximum(run_length, 1), 0)
        episodes += closing
        run_length = np.where(dry, run_length + 1, 0)
        run_magnitude = np.where(dry, run_magnitude + np.abs(month), 0)

    missing = ~np.isfinite(spi).any(axis=0)
    intensity = np.divide(
        intensity_sum, episodes, out=np.zeros(shape), where=episodes > 0
    )
    return tuple(np.where(missing, np.nan, x) for x in (duration, magnitude, intensity))
