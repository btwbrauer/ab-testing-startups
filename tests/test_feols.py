"""Absorbed fixed effects against the dummy regression they stand in for.

Absorbing a fixed effect is the Frisch-Waugh-Lovell theorem applied to a block
of dummies, so on a panel small enough to hold every dummy the two must agree
on the slope and on the fit. The reference is the statsmodels path in ``ols``,
which is itself checked against the normal equations in test_estimators.py.
"""

from typing import cast

import numpy as np
import numpy.typing as npt
import pandas as pd
import pytest

from em_project.estimators import feols, fepois, ols

FIRMS = 40
WEEKS = 6


def _panel(seed: int = 20261113) -> pd.DataFrame:
    """Draw a firm-week panel whose regressor is correlated with the firm effect."""
    rng = np.random.default_rng(seed)
    firm = np.repeat(np.arange(FIRMS), WEEKS)
    week = np.tile(np.arange(WEEKS), FIRMS)
    firm_effect = rng.normal(size=FIRMS)[firm]
    week_effect = rng.normal(size=WEEKS)[week]
    x = firm_effect + rng.normal(size=FIRMS * WEEKS)
    y = 0.5 * x + 2.0 * firm_effect + week_effect + rng.normal(size=FIRMS * WEEKS)
    return pd.DataFrame({"firm": firm, "week": week, "x": x, "y": y})


def test_absorbing_matches_the_dummy_regression() -> None:
    panel = _panel()
    absorbed = feols("y ~ x | firm + week", panel)
    dummies = ols("y ~ x + C(firm) + C(week)", panel)

    assert absorbed["x"].coef == pytest.approx(dummies["x"].coef, rel=1e-8)
    assert absorbed.r_squared == pytest.approx(dummies.r_squared, rel=1e-8)
    assert absorbed.n_obs == FIRMS * WEEKS


def test_absorbed_effects_have_no_rows() -> None:
    fit = feols("y ~ x | firm + week", _panel())
    assert [estimate.term for estimate in fit] == ["x"]


def test_dropping_the_firm_effect_brings_back_the_omitted_variable_bias() -> None:
    # x and the firm effect are positively correlated and the firm effect
    # raises y, so leaving it out biases the slope upwards, as in Table 2 of
    # the paper, where the coefficient falls once firm fixed effects enter.
    panel = _panel()
    with_firm = feols("y ~ x | firm + week", panel)
    without_firm = feols("y ~ x | week", panel)
    assert without_firm["x"].coef > with_firm["x"].coef


def test_cluster_names_the_column_in_the_label() -> None:
    fit = feols("y ~ x | firm + week", _panel(), cluster="firm")
    assert fit.se_label == "clustered by firm"
    assert fit["x"].std_err > 0


def test_without_cluster_the_errors_are_robust() -> None:
    fit = feols("y ~ x | firm + week", _panel())
    assert fit.se_label == "robust (HC1)"


def test_unknown_cluster_column_is_refused() -> None:
    with pytest.raises(ValueError, match="nope"):
        feols("y ~ x | firm + week", _panel(), cluster="nope")


def _counts(seed: int = 20261114, firms: int = 300, weeks: int = 8) -> pd.DataFrame:
    """Draw counts whose log mean is 0.5 x plus a firm and a week effect."""
    rng = np.random.default_rng(seed)
    firm = np.repeat(np.arange(firms), weeks)
    week = np.tile(np.arange(weeks), firms)
    firm_effect = rng.normal(scale=0.5, size=firms)[firm]
    x = firm_effect + rng.normal(size=firms * weeks)
    mean = np.exp(1.0 + 0.5 * x + firm_effect + 0.1 * week)
    y = rng.poisson(mean).astype(float)
    return pd.DataFrame({"firm": firm, "week": week, "x": x, "y": y})


def test_poisson_recovers_the_slope_of_the_log_mean() -> None:
    fit = fepois("y ~ x | firm + week", _counts(), cluster="firm")
    assert fit["x"].coef == pytest.approx(0.5, abs=0.03)
    assert fit.se_label == "clustered by firm"


def test_poisson_slope_ignores_the_unit_of_the_outcome() -> None:
    # Unlike log(y + 1), which changes when visits are counted
    # in thousands, the Poisson coefficient does not.
    counts = _counts()
    thousands = counts.assign(y=counts["y"] * 1000)
    raw = fepois("y ~ x | firm + week", counts)
    scaled = fepois("y ~ x | firm + week", thousands)
    assert scaled["x"].coef == pytest.approx(raw["x"].coef, rel=1e-6)

    log_raw = feols("np.log1p(y) ~ x | firm + week", counts)
    log_scaled = feols("np.log1p(y) ~ x | firm + week", thousands)
    assert log_scaled["x"].coef != pytest.approx(log_raw["x"].coef, rel=1e-3)


def _trending_panel(seed: int = 20261124) -> pd.DataFrame:
    """Draw a panel in which treatment timing follows a firm-specific growth trend."""
    rng = np.random.default_rng(seed)
    firm = np.repeat(np.arange(FIRMS), WEEKS)
    week = np.tile(np.arange(WEEKS), FIRMS)
    growth = rng.normal(size=FIRMS)[firm]
    x = growth * week + rng.normal(size=FIRMS * WEEKS)
    z = rng.normal(size=FIRMS * WEEKS)
    y = (
        0.5 * x
        - 0.3 * z
        + 3.0 * growth * week
        + rng.normal(size=FIRMS)[firm]
        + rng.normal(size=WEEKS)[week]
        + rng.normal(size=FIRMS * WEEKS)
    )
    keep = rng.random(FIRMS * WEEKS) > 0.1  # unbalanced, as with the zeros dropped
    frame = pd.DataFrame({"firm": firm, "week": week, "x": x, "z": z, "y": y})
    return frame[keep].reset_index(drop=True)


def test_firm_trends_match_the_dummy_regression() -> None:
    # The reference holds a dummy per firm, a trend per firm and a dummy per
    # week, solved by least squares. Built by hand: patsy's C(firm):week does
    # not code the per-firm slopes this way once C(week) is in the formula.
    panel = _trending_panel()
    absorbed = feols(
        "y ~ x + z | firm + week", panel, cluster="firm", trend=("firm", "week")
    )
    firms = pd.get_dummies(panel["firm"], dtype=float).to_numpy()
    weeks = pd.get_dummies(panel["week"], dtype=float).to_numpy()
    trends = firms * panel["week"].to_numpy(dtype=float)[:, None]
    design = np.column_stack([panel[["x", "z"]].to_numpy(), firms, trends, weeks])
    # numpy's stubs leave lstsq's solution untyped; it is a float vector.
    dummies = cast(
        "npt.NDArray[np.float64]",
        np.linalg.lstsq(design, panel["y"].to_numpy(dtype=float), rcond=None)[0],
    )

    assert absorbed["x"].coef == pytest.approx(dummies[0], rel=1e-9)
    assert absorbed["z"].coef == pytest.approx(dummies[1], rel=1e-9)
    assert absorbed.n_obs == len(panel)


def test_firm_trends_refuse_a_formula_they_cannot_take_apart() -> None:
    with pytest.raises(ValueError, match="plain column names"):
        feols("np.log1p(y) ~ x | firm + week", _panel(), trend=("firm", "week"))
    with pytest.raises(ValueError, match="must be one of the fixed effects"):
        feols("y ~ x | week", _panel(), trend=("firm", "week"))
