"""Regression tables in the shape a paper prints them.

One column per specification, one row per coefficient, standard errors in
parentheses below the estimate, sample size and fit at the bottom. The output is
a plain frame, ready to display or to render further.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from collections.abc import Sequence

    from em_project.estimators import Fit

__all__ = ["regression_table"]


def regression_table(
    fits: Sequence[Fit],
    *,
    labels: Sequence[str] | None = None,
    terms: Sequence[str] | None = None,
    digits: int = 3,
    drop_intercept: bool = False,
) -> pd.DataFrame:
    """Lay several specifications out side by side.

    Parameters
    ----------
    fits
        The fitted models, left to right.
    labels
        Column headers. Defaults to ``"(1)"``, ``"(2)"``, and so on.
    terms
        Coefficients to show, in this order. Defaults to every term that appears
        in any model, in first-appearance order.
    digits
        Decimal places for coefficients and standard errors.
    drop_intercept
        Omit the ``Intercept`` row, as most published tables do.

    Returns
    -------
    pandas.DataFrame
        Indexed by coefficient name, with an empty-named row per standard error
        and trailing ``N`` and ``R2`` rows.

    Raises
    ------
    ValueError
        ``fits`` is empty, or ``labels`` has a different length than ``fits``.

    Examples
    --------
    >>> regression_table([fit_a, fit_b], labels=["OLS", "IV"])  # doctest: +SKIP
    """
    if not fits:
        msg = "regression_table needs at least one fit."
        raise ValueError(msg)
    if labels is not None and len(labels) != len(fits):
        msg = f"Got {len(labels)} labels for {len(fits)} fits."
        raise ValueError(msg)

    headers = (
        list(labels)
        if labels is not None
        else [f"({i})" for i in range(1, len(fits) + 1)]
    )

    if terms is None:
        seen: dict[str, None] = {}
        for fit in fits:
            for estimate in fit:
                seen.setdefault(estimate.term, None)
        row_terms = list(seen)
    else:
        row_terms = list(terms)

    if drop_intercept:
        row_terms = [t for t in row_terms if t != "Intercept"]

    index: list[str] = []
    rows: list[list[str]] = []

    for term in row_terms:
        coef_cells: list[str] = []
        se_cells: list[str] = []
        for fit in fits:
            try:
                estimate = fit[term]
            except KeyError:
                coef_cells.append("")
                se_cells.append("")
                continue
            coef_cells.append(f"{estimate.coef:.{digits}f}{estimate.stars}")
            se_cells.append(f"({estimate.std_err:.{digits}f})")
        index.extend([term, ""])
        rows.extend([coef_cells, se_cells])

    index.append("N")
    rows.append([f"{fit.n_obs:,}" for fit in fits])
    index.append("R2")
    rows.append([f"{fit.r_squared:.{digits}f}" for fit in fits])
    index.append("Std. errors")
    rows.append([fit.se_label for fit in fits])

    table = pd.DataFrame(rows, columns=pd.Index(headers), index=pd.Index(index))
    table.index.name = ""
    return table
