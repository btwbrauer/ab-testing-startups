"""OLS against an independent reference, not against itself.

statsmodels is the thing under test, so the expected values come from the normal
equations solved directly with numpy. If both were wrong in the same way the
test would pass, which is why the closed-form case below is also checked against
coefficients known by construction.
"""

import warnings

import numpy as np
import pandas as pd
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from em_project.estimators import Estimate, ols


def _reference_ols(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Solve (X'X)^-1 X'y with an intercept column prepended."""
    design = np.column_stack([np.ones(len(x)), x])
    coefficients, *_ = np.linalg.lstsq(design, y, rcond=None)
    return coefficients


def test_recovers_coefficients_known_by_construction() -> None:
    x = np.arange(50, dtype=float)
    y = 2.0 + 3.0 * x
    fit = ols("y ~ x", pd.DataFrame({"x": x, "y": y}), se="nonrobust")

    assert fit["Intercept"].coef == pytest.approx(2.0, abs=1e-8)
    assert fit["x"].coef == pytest.approx(3.0, abs=1e-8)
    assert fit.r_squared == pytest.approx(1.0, abs=1e-12)
    assert fit.n_obs == 50


def test_matches_the_normal_equations_on_noisy_data() -> None:
    rng = np.random.default_rng(20260921)
    x = rng.normal(size=200)
    y = 1.5 - 0.75 * x + rng.normal(scale=0.5, size=200)
    frame = pd.DataFrame({"x": x, "y": y})

    fit = ols("y ~ x", frame, se="nonrobust")
    expected = _reference_ols(y, x)

    assert fit["Intercept"].coef == pytest.approx(expected[0], rel=1e-10)
    assert fit["x"].coef == pytest.approx(expected[1], rel=1e-10)


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    # A flat line has no explained variance, so R-squared is 0/0 and
    # statsmodels warns. That case is degenerate rather than interesting and
    # gets its own test below.
    slope=st.floats(min_value=0.01, max_value=50, allow_nan=False),
    intercept=st.floats(min_value=-50, max_value=50, allow_nan=False),
)
def test_exact_fit_for_any_line(slope: float, intercept: float) -> None:
    x = np.linspace(-5, 5, 40)
    frame = pd.DataFrame({"x": x, "y": intercept + slope * x})

    fit = ols("y ~ x", frame, se="nonrobust")

    assert fit["x"].coef == pytest.approx(slope, abs=1e-7)
    assert fit["Intercept"].coef == pytest.approx(intercept, abs=1e-7)


def test_flat_line_has_no_meaningful_r_squared() -> None:
    x = np.linspace(-5, 5, 40)
    frame = pd.DataFrame({"x": x, "y": np.full_like(x, 3.0)})

    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        fit = ols("y ~ x", frame, se="nonrobust")

    assert fit["x"].coef == pytest.approx(0.0, abs=1e-9)
    assert fit["Intercept"].coef == pytest.approx(3.0, abs=1e-9)
    # 1 - ssr/tss with both terms at floating-point noise: the result is nan
    # or an infinity depending on which noise is larger. Either way it is not
    # a number anyone should report.
    assert not np.isfinite(fit.r_squared)


def test_robust_errors_differ_from_homoskedastic_under_heteroskedasticity() -> None:
    rng = np.random.default_rng(7)
    x = rng.uniform(1, 10, size=400)
    y = 1.0 + 0.5 * x + rng.normal(scale=x, size=400)
    frame = pd.DataFrame({"x": x, "y": y})

    classical = ols("y ~ x", frame, se="nonrobust")["x"]
    robust = ols("y ~ x", frame, se="HC1")["x"]

    assert classical.coef == pytest.approx(robust.coef, rel=1e-12)
    assert classical.std_err != pytest.approx(robust.std_err, rel=1e-6)


def test_clustering_requires_an_existing_column() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, 2.0, 3.0]})
    with pytest.raises(ValueError, match="not in the data"):
        ols("y ~ x", frame, cluster="firm")


def test_cluster_se_type_without_a_column_is_rejected() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, 2.0, 3.0]})
    with pytest.raises(ValueError, match="needs a cluster column"):
        ols("y ~ x", frame, se="cluster")


def test_unknown_term_lists_what_was_estimated() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, 2.5, 2.9]})
    fit = ols("y ~ x", frame)
    with pytest.raises(KeyError, match="Estimated terms"):
        _ = fit["z"]


@pytest.mark.parametrize(
    ("p_value", "expected"),
    [(0.001, "***"), (0.03, "**"), (0.07, "*"), (0.5, "")],
)
def test_significance_markers(p_value: float, expected: str) -> None:
    estimate = Estimate("x", 1.0, 0.1, 10.0, p_value, 0.8, 1.2)
    assert estimate.stars == expected


def test_to_frame_has_one_row_per_coefficient() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "z": [2.0, 1.0, 4.0, 3.0]})
    frame["y"] = 1.0 + 2.0 * frame["x"] - 0.5 * frame["z"]
    fit = ols("y ~ x + z", frame)

    tidy = fit.to_frame()
    assert list(tidy["term"]) == ["Intercept", "x", "z"]
    assert len(tidy) == len(fit.estimates)
