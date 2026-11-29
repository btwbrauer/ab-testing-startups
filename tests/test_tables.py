"""Regression tables keep every specification's numbers in its own column."""

import numpy as np
import pandas as pd
import pytest

from em_project.estimators import Fit, ols
from em_project.tables import regression_table


def _two_fits() -> tuple[Fit, Fit]:
    rng = np.random.default_rng(1)
    frame = pd.DataFrame(
        {
            "x": rng.normal(size=120),
            "z": rng.normal(size=120),
        }
    )
    frame["y"] = 1.0 + 2.0 * frame["x"] - 0.5 * frame["z"] + rng.normal(size=120)
    return ols("y ~ x", frame), ols("y ~ x + z", frame)


def test_columns_and_footer_rows() -> None:
    short, long = _two_fits()
    table = regression_table([short, long], labels=["OLS", "OLS + z"])

    assert list(table.columns) == ["OLS", "OLS + z"]
    assert table.index[-3:].tolist() == ["N", "R2", "Std. errors"]


def test_term_absent_from_one_model_leaves_a_blank() -> None:
    short, long = _two_fits()
    table = regression_table([short, long])

    # The index repeats "" for every standard-error row, so .loc returns a
    # value whose static type is ambiguous. Reading the row as strings is both
    # what the assertion means and what keeps it typed.
    omitting, controlling = (str(cell) for cell in table.loc["z"])
    assert omitting == ""
    assert controlling != ""


def test_dropping_the_intercept() -> None:
    short, _ = _two_fits()
    table = regression_table([short], drop_intercept=True)
    assert "Intercept" not in table.index


def test_label_count_must_match() -> None:
    short, long = _two_fits()
    with pytest.raises(ValueError, match="2 fits"):
        regression_table([short, long], labels=["only one"])


def test_empty_input_is_rejected() -> None:
    with pytest.raises(ValueError, match="at least one fit"):
        regression_table([])
